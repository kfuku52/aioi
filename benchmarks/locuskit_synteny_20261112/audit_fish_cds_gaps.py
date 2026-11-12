"""Classify incomplete Danio CDS using sequence hashes from the frozen recovery audit."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re
import time

from recover_genomic_proteins import CODONS, REVERSE, annotation, fetch, sha


def classify(sequence, origin, segments):
    reverse = segments[0][3] == "-"
    ordered = sorted(segments, key=lambda row: row[1], reverse=reverse)
    parts = []
    length = 0
    phase_valid = True
    for _, start, end, _, phase in ordered:
        phase_valid &= phase == -length % 3
        dna = sequence[start - origin:end - origin + 1]
        parts.append(dna.translate(REVERSE)[::-1] if reverse else dna)
        length += len(dna)

    cds = "".join(parts)
    stops = sum(CODONS.get(cds[index:index + 3]) == "*" for index in range(0, length - 3, 3))
    gaps = sum(
        any(start - origin < run.end() and end - origin >= run.start()
            for _, start, end, _, _ in segments)
        for run in re.finditer(r"N{10,}", sequence)
    )
    return {
        "status": "verified",
        "gap_runs_overlapping_cds": gaps,
        "cds_n_bases": cds.count("N"),
        "cds_other_ambiguous_bases": sum(base not in "ACGTN" for base in cds),
        "cds_bases": length,
        "phase_valid": phase_valid and length % 3 == 0,
        "known_internal_stops": stops,
    }


def inspect(row, segments, deadline):
    chromosome, start, end = row["interval"]
    if min(segment[1] for segment in segments) != start or max(segment[2] for segment in segments) != end:
        raise ValueError(f"CDS coordinates changed for {row['gene']}")
    output = {key: row[key] for key in ("gene", "protein", "interval", "strand")}
    try:
        sequence = fetch(chromosome, start, end, deadline)
    except (ValueError, OSError) as error:
        return output | {"status": "invalid_genome_response", "error": str(error)}
    if sequence is None:
        return output | {"status": "acquisition_failed"}
    digest = hashlib.sha256(sequence.encode()).hexdigest()
    if digest != row["dna_sha256"]:
        return output | {"status": "sequence_changed", "dna_sha256": digest}
    return output | {"dna_sha256": digest} | classify(sequence, start, segments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("gff", "prior", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with gzip.open(args.prior, "rt") as stream:
        prior = json.load(stream)
    if sha(args.gff) != prior["gff_sha256"]:
        raise ValueError("GFF does not match the recovery audit")
    rows = [row for row in prior["rows"] if row["kind"] == "blank" and "dna_sha256" in row]
    if len(rows) != 41:
        raise ValueError("Unexpected number of previously acquired blank loci")
    models = annotation(args.gff)
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda row: inspect(row, models[row["gene"]][row["protein"]], start + 180), rows))

    verified = [row for row in results if row["status"] == "verified"]
    overlapping = [row for row in verified if row["gap_runs_overlapping_cds"]]
    eligible = [row for row in overlapping if row["phase_valid"] and row["cds_bases"] >= 120
                and row["known_internal_stops"] == 0]
    summary = {"n": len(results), "verified": len(verified), "gap_overlaps_cds": len(overlapping),
               "eligible": len(eligible), "any_cds_N": sum(bool(row["cds_n_bases"]) for row in verified),
               "short_cds": sum(row["cds_bases"] < 120 for row in verified),
               "invalid_phase_or_length": sum(not row["phase_valid"] for row in verified),
               "known_internal_stop": sum(bool(row["known_internal_stops"]) for row in verified)}
    report = {"prior_sha256": sha(args.prior), "gff_sha256": prior["gff_sha256"],
              "wall_s": time.monotonic() - start, "summary": summary, "rows": results}
    args.output.write_bytes(gzip.compress((json.dumps(report, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
