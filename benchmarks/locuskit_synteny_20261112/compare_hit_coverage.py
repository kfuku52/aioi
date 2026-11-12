"""Screen full-length coverage before clustering LOCUSKIT neighbor proteins."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

from locuskit.neighbors import groups_from_hits, select_proteins

from compare_copy_links import copy_links, pair


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_hits(diamond, temp, deadline):
    common = ["--threads", "1"]
    commands = [
        ["makedb", "--in", "neighbors.faa", "--db", "neighbors", *common],
        ["blastp", "--query", "neighbors.faa", "--db", "neighbors", "--out", "raw.tsv",
         "--outfmt", "6", "qseqid", "sseqid", "evalue", "qstart", "qend", "qlen",
         "sstart", "send", "slen", "--evalue", "0.01", "--max-target-seqs", "2000", *common],
    ]
    for command in commands:
        subprocess.run([diamond, *command], cwd=temp, capture_output=True, check=True,
                       timeout=max(0, deadline - time.monotonic()))


def regroup(diamond, proteins, keys, directory, deadline):
    selected = select_proteins(proteins, directory / "neighbors.faa", {g for _, g in keys})
    if len(selected) >= 2:
        write_hits(diamond, directory, deadline)
    else:
        (directory / "raw.tsv").touch()
    counts = Counter()
    baseline = directory / "all.tsv"
    candidate = directory / "full.tsv"
    with ((directory / "raw.tsv").open() as raw, baseline.open("w") as all_hits,
          candidate.open("w") as full_hits):
        for line in raw:
            query, subject, value, *coordinates = line.rstrip("\n").split("\t")
            qs, qe, qlen, ss, se, slen = map(int, coordinates)
            edge = f"{query}\t{subject}\t{value}\n"
            all_hits.write(edge)
            if query != subject:
                counts["edges"] += 1
            if (abs(qe - qs) + 1) * 10 >= qlen * 7 and (abs(se - ss) + 1) * 10 >= slen * 7:
                full_hits.write(edge)
            elif query != subject:
                counts["excluded_edges"] += 1
    original = groups_from_hits(baseline, keys, 0.01, searched=selected)
    filtered = groups_from_hits(candidate, keys, 0.01, searched=selected)
    counts["selected"] = len(selected)
    counts["split_genes"] = sum(original[key][1] != filtered[key][1] for key in original)
    return original, filtered, counts


def score(context, mapping, rename, outgroups, labels):
    predicted, usable = copy_links(context, mapping, rename, outgroups)
    return {"usable_species": usable,
            "links": [[*edge, value, labels.get(edge)] for edge, value in sorted(predicted.items())]}


def case_run(job):
    cohort, diamond, case, record = job
    family = case["family"]
    start = time.monotonic()
    context = cohort / "results" / family / "context/context.tsv"
    if record["status"] != "success" or digest(context) != record["context_sha256"]:
        return {"family": family, "status": "invalid_baseline"}
    mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
    rename = {original: gene for gene, original in case["genes"].items()}
    outgroups = set(case["outgroups"])
    labels = {pair(a, b): value for a, b, value in case["reference"]}
    with context.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        rows = list(reader)
        fields = reader.fieldnames
    keys = {(row["species_id"], row["neighbor_id"]) for row in rows
            if row["record_type"] == "neighbor"}
    baseline = score(context, mapping, rename, outgroups, labels)
    with tempfile.TemporaryDirectory(prefix="locuskit-hit-coverage-") as directory:
        root = Path(directory)
        try:
            original, filtered, counts = regroup(diamond, cohort / "yeast/proteins.faa",
                                                 keys, root, start + 180)
        except subprocess.TimeoutExpired:
            return {"family": family, "status": "timeout"}
        except subprocess.CalledProcessError as error:
            return {"family": family, "status": "failed", "returncode": error.returncode}
        for row in rows:
            if row["record_type"] != "neighbor":
                continue
            key = row["species_id"], row["neighbor_id"]
            group, size = original.get(key, ("", ""))
            if (group, str(size)) != (row["group_id"], row["group_size"]):
                return {"family": family, "status": "group_mismatch", "locus": key,
                        "expected": [row["group_id"], row["group_size"]],
                        "actual": [group, size]}
            group, size = filtered.get(key, ("", ""))
            row["group_id"], row["group_size"] = group, str(size)
        candidate = root / "context.tsv"
        with candidate.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        filtered_score = score(candidate, mapping, rename, outgroups, labels)
        filtered_sha = digest(candidate)
    return {"family": family, "status": "success", "graph": counts,
            "baseline": baseline, "coverage": filtered_score, "coverage_sha256": filtered_sha,
            "wall_s": time.monotonic() - start}


def summarize(rows):
    total = Counter()
    for row in rows:
        if row["status"] != "success":
            continue
        total.update(row["graph"])
        total["families_with_split"] += row["graph"]["split_genes"] > 0
        before = {(a, b): (prediction, truth) for a, b, prediction, truth in row["baseline"]["links"]}
        after = {(a, b): (prediction, truth) for a, b, prediction, truth in row["coverage"]["links"]}
        old_correct = {edge for edge, (p, truth) in before.items() if p == truth}
        new_correct = {edge for edge, (p, truth) in after.items() if p == truth}
        newly_wrong = {edge for edge, (p, truth) in after.items()
                       if truth is not None and p != truth and before.get(edge) != (p, truth)}
        total["families_added_correct"] += bool(new_correct - old_correct)
        total["families_lost_correct"] += bool(old_correct - new_correct)
        total["newly_wrong"] += len(newly_wrong)
        total["links_added_correct"] += len(new_correct - old_correct)
        total["links_lost_correct"] += len(old_correct - new_correct)
        for arm, links in (("baseline", before), ("coverage", after)):
            total[f"{arm}_correct"] += sum(p == truth for p, truth in links.values())
            total[f"{arm}_wrong"] += sum(truth is not None and p != truth for p, truth in links.values())
            total[f"{arm}_unlabeled"] += sum(truth is None for p, truth in links.values())
    return {"statuses": dict(Counter(row["status"] for row in rows)), "totals": dict(total)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("diamond", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    diamond = args.diamond.resolve()
    diamond_sha = digest(diamond)
    if diamond_sha != "36b7b88ddcc8c1318a77283b4e95e2dad4ff9fe1d6966b3c9f8b29512eb1aff4":
        raise ValueError("Wrong DIAMOND build")
    manifest = args.cohort / "manifest.json"
    inventory = args.cohort / "results.jsonl"
    cases = json.loads(manifest.read_text())["cases"]
    records = {row["family"]: row["context"] for row in map(json.loads, inventory.read_text().splitlines())}
    if len(cases) != 158 or len(records) != 158 or {case["family"] for case in cases} != records.keys():
        raise ValueError("Unexpected yeast inventory")
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(case_run, ((args.cohort, diamond, case, records[case["family"]])
                                        for case in cases)))
    summary = summarize(rows)
    result = {"summary": summary, "rows": rows, "wall_s": time.monotonic() - start,
              "diamond_sha256": diamond_sha, "manifest_sha256": digest(manifest),
              "inventory_sha256": digest(inventory),
              "proteins_sha256": digest(args.cohort / "yeast/proteins.faa")}
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
