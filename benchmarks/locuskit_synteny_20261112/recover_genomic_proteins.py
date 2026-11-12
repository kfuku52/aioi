"""Reconstruct annotated fish CDS from the corresponding genomic assembly."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode

from audit_fish_inputs import sha
from prepare_fish_panel import proteins


API = "https://api.genome.ucsc.edu/getData/sequence"
STANDARD = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODONS = dict(zip(map("".join, product("TCAG", repeat=3)), STANDARD, strict=True))
REVERSE = str.maketrans("ACGT", "TGCA")
N_CONTROLS = 60


def peptide_inventory(path):
    all_sequences = {}
    with gzip.open(path, "rt") as stream:
        protein, lines = None, []
        for line in stream:
            if line.startswith(">"):
                if protein is not None:
                    all_sequences[protein] = "".join(lines).rstrip("*")
                protein = line[1:].split()[0].split(".")[0]
                lines = []
            else:
                lines.append(line.strip())
        if protein is not None:
            all_sequences[protein] = "".join(lines).rstrip("*")
    return all_sequences


def annotation(path):
    genes = {}
    features = defaultdict(list)
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith("##FASTA"):
                break
            if line.startswith("#"):
                continue
            chromosome, _, kind, start, end, _, strand, phase, attrs = line.rstrip("\n").split("\t")
            if kind not in ("mRNA", "CDS"):
                continue
            values = dict(item.split("=", 1) for item in attrs.split(";") if "=" in item)
            if kind == "mRNA":
                genes[values["ID"]] = values["Parent"].removeprefix("gene:")
            elif "protein_id" in values:
                features[(values["protein_id"], values["Parent"])].append(
                    (chromosome, int(start), int(end), strand, int(phase)))
    models = defaultdict(dict)
    for (protein, transcript), segments in features.items():
        if transcript in genes:
            if protein in models[genes[transcript]]:
                raise ValueError(f"Ambiguous CDS model for {protein}")
            models[genes[transcript]][protein] = segments
    return models


def contexts(panel, archive):
    with gzip.open(archive, "rt") as stream:
        frozen = {family: row["sha256"] for family, row in json.load(stream)["results"].items()}
    if len(frozen) != 120:
        raise ValueError("Wrong frozen fish panel")
    observed, blank = defaultdict(dict), {}
    for family, expected in frozen.items():
        path = panel / "families" / family / "context.tsv"
        if sha(path) != expected:
            raise ValueError(f"Unverified context {family}")
        with path.open() as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["species_id"] != "Danio.rerio" or row["record_type"] != "neighbor":
                    continue
                gene = row["neighbor_id"]
                interval = (row["seqid"], int(row["start"]), int(row["end"]), row["strand"])
                if row["group_id"]:
                    observed[family][gene] = interval
                elif blank.setdefault(gene, interval) != interval:
                    raise ValueError(f"Conflicting loci for {gene}")
    return observed, blank


def valid_span(interval, segments):
    chrom, start, end, strand = interval
    if not chrom.isdigit() or not 1 <= int(chrom) <= 25 or end - start + 1 > 100_000:
        return False
    return bool(segments) and all(c == chrom and s == strand and start <= a <= b <= end
                                  for c, a, b, s, _ in segments)


def make_jobs(observed, blank, representative, models, raw):
    selected = set()
    jobs = []
    for family in sorted(observed, key=lambda name: hashlib.sha256(name.encode()).digest()):
        for gene in sorted(observed[family], key=lambda name: hashlib.sha256(name.encode()).digest()):
            if gene in selected or gene not in representative:
                continue
            protein, reference = representative[gene]
            protein = protein.split(".")[0]
            segments = models[gene].get(protein, [])
            if valid_span(observed[family][gene], segments):
                jobs.append(("masked", family, gene, protein, segments, reference))
                selected.add(gene)
                break
        if len(selected) == N_CONTROLS:
            break
    for gene, interval in sorted(blank.items()):
        options = models[gene]
        if len(options) == 1:
            protein, segments = next(iter(options.items()))
            if valid_span(interval, segments):
                jobs.append(("blank", None, gene, protein, segments, raw.get(protein)))
                continue
        jobs.append(("blank", None, gene, None, [], None))
    return jobs


def fetch(chromosome, start, end, deadline):
    params = urlencode({"genome": "danRer11", "chrom": f"chr{chromosome}",
                        "start": start - 1, "end": end})
    for _ in range(2):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        process = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--max-time",
                                  str(min(20, remaining)), API + "?" + params],
                                 capture_output=True, text=True)
        if process.returncode:
            time.sleep(0.25)
            continue
        data = json.loads(process.stdout)
        if (data.get("genome"), data.get("chrom"), data.get("start"), data.get("end")) != (
                "danRer11", f"chr{chromosome}", start - 1, end):
            raise ValueError("UCSC returned a different assembly or interval")
        dna = data["dna"].upper()
        if len(dna) != end - start + 1:
            raise ValueError("UCSC returned the wrong number of bases")
        return dna
    return None


def translate(sequence, origin, segments):
    reverse = segments[0][3] == "-"
    ordered = sorted(segments, key=lambda row: row[1], reverse=reverse)
    parts = []
    total = 0
    for _, start, end, _, phase in ordered:
        if phase != -total % 3:
            return None
        dna = sequence[start - origin:end - origin + 1]
        parts.append(dna.translate(REVERSE)[::-1] if reverse else dna)
        total += len(dna)
    cds = "".join(parts)
    if len(cds) % 3 or set(cds) - set("ACGT"):
        return None
    amino = "".join(CODONS[cds[index:index + 3]] for index in range(0, len(cds), 3)).rstrip("*")
    return amino if amino and "*" not in amino else None


def recover(job, deadline):
    kind, family, gene, protein, segments, reference = job
    row = {"kind": kind, "family": family, "gene": gene, "protein": protein}
    if not segments:
        return row | {"status": "no_unique_eligible_cds"}
    chromosome = segments[0][0]
    start = min(segment[1] for segment in segments)
    end = max(segment[2] for segment in segments)
    row["interval"] = [chromosome, start, end]
    row["strand"] = segments[0][3]
    try:
        dna = fetch(chromosome, start, end, deadline)
    except (ValueError, OSError) as error:
        return row | {"status": "invalid_genome_response", "error": str(error)}
    if dna is None:
        return row | {"status": "acquisition_failed"}
    row["dna_sha256"] = hashlib.sha256(dna.encode()).hexdigest()
    peptide = translate(dna, start, segments)
    if peptide is None or (kind == "blank" and (len(peptide) < 40 or not peptide.startswith("M"))):
        return row | {"status": "incomplete_translation"}
    row["protein_sha256"] = hashlib.sha256(peptide.encode()).hexdigest()
    if reference is None:
        return row | {"status": "unverified_translation", "length": len(peptide)}
    return row | {"status": "exact" if peptide == reference else "different", "length": len(peptide)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("gff", "peptides", "panel", "audit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    inventory = json.loads((args.panel / "audit.json").read_text())["inputs"]
    if sha(args.gff) != inventory["coordinates"]["Danio.rerio"] or sha(args.peptides) != (
            inventory["proteins"]["Danio.rerio"]):
        raise ValueError("Unexpected Ensembl input")
    observed, blank = contexts(args.panel, args.audit)
    jobs = make_jobs(observed, blank, proteins(args.peptides), annotation(args.gff),
                     peptide_inventory(args.peptides))
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda job: recover(job, start + 300), jobs))
    summary = {kind: dict(Counter(row["status"] for row in rows if row["kind"] == kind))
               for kind in ("masked", "blank")}
    result = {"summary": summary, "rows": rows, "wall_s": time.monotonic() - start,
              "gff_sha256": sha(args.gff), "peptides_sha256": sha(args.peptides)}
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
