"""Development comparison of neighborhood groups and direct protein hits."""

import argparse
import csv
import hashlib
import json
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path

from locuskit.neighbors import select_proteins

from compare_copy_links import copy_links, pair


def reciprocal_hits(diamond, proteins, neighbors, focal_genes, temp):
    deadline = time.monotonic() + 180
    selected = select_proteins(proteins, temp / "neighbors.faa", set(neighbors))
    if len(selected) < 2:
        return set(), selected, []
    subprocess.run([diamond, "makedb", "--in", "neighbors.faa", "--db", "neighbors",
                    "--threads", "1"], cwd=temp, capture_output=True, check=True,
                   timeout=max(0.0, deadline - time.monotonic()))
    fields = ("qseqid", "sseqid", "evalue", "bitscore", "pident", "qstart", "qend", "qlen",
              "sstart", "send", "slen")
    search = subprocess.run([diamond, "blastp", "--query", "neighbors.faa", "--db", "neighbors",
                             "--outfmt", "6", *fields, "--evalue", "0.01", "--max-target-seqs",
                             "2000", "--threads", "1"], cwd=temp, capture_output=True, text=True,
                            check=True, timeout=max(0.0, deadline - time.monotonic()))
    by_query = defaultdict(dict)
    hits = []
    for line in search.stdout.splitlines():
        q, s, e, bits, identity, qs, qe, ql, ss, se, sl = line.split("\t")
        if q not in selected or s not in selected:
            raise ValueError("Unexpected DIAMOND sequence identifier")
        if q in focal_genes or s in focal_genes or neighbors[q] == neighbors[s]:
            continue
        score = float(bits)
        key = q, neighbors[s]
        by_query[key][s] = max(by_query[key].get(s, 0.0), score)
        hits.append([q, s, float(e), score, float(identity),
                     (abs(int(qe) - int(qs)) + 1) / int(ql),
                     (abs(int(se) - int(ss)) + 1) / int(sl)])
    best = {}
    for key, options in by_query.items():
        peak = max(options.values())
        tied = [gene for gene, score in options.items() if score == peak]
        if len(tied) == 1:
            best[key] = tied[0]
    reciprocal = {pair(q, s) for (q, _), s in best.items() if best.get((s, neighbors[q])) == q}
    return reciprocal, selected, [hit + [pair(*hit[:2]) in reciprocal] for hit in hits]


def direct_links(rows, mapping, rename, outgroups, edges, selected):
    by_species = defaultdict(list)
    for gene, species in mapping.items():
        if gene not in outgroups:
            by_species[species].append(gene)
    neighborhoods = defaultdict(set)
    sides = {g: (set(), set()) for g in mapping}
    original = {g: physical for physical, g in rename.items()}
    for row in rows:
        if row["record_type"] == "neighbor":
            gene = rename[row["focal_id"]]
            neighbor = row["neighbor_id"]
            neighborhoods[gene].add(neighbor)
            if neighbor in selected and neighbor not in rename:
                sides[gene][int(int(row["offset"]) > 0)].add(neighbor)
    usable = []
    for genes in by_species.values():
        if len(genes) != 2:
            continue
        a, b = sorted(genes)
        if (min(map(len, sides[a] + sides[b])) >= 2
                and not neighborhoods[a] & neighborhoods[b]
                and original[a] not in neighborhoods[b] and original[b] not in neighborhoods[a]):
            usable.append((a, b))

    def paired(a, b):
        return all(any(pair(x, y) in edges for x, y in product(left, right))
                   for left, right in zip(sides[a], sides[b], strict=True))

    predictions = {}
    for (a, other_a), (b, other_b) in combinations(usable, 2):
        parallel = paired(a, b) and paired(other_a, other_b)
        crossed = paired(a, other_b) and paired(other_a, b)
        if parallel != crossed:
            predictions.update({pair(a, b): crossed, pair(other_a, other_b): crossed,
                                pair(a, other_b): parallel, pair(other_a, b): parallel})
    return predictions


def case_run(job):
    cohort, diamond, case, record = job
    family = case["family"]
    start = time.monotonic()
    context = cohort / "results" / family / "context/context.tsv"
    if hashlib.sha256(context.read_bytes()).hexdigest() != record["context_sha256"]:
        raise ValueError(f"Unverified archived context {family}")
    mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
    rename = {original: gene for gene, original in case["genes"].items()}
    with context.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    neighbors = {row["neighbor_id"]: row["species_id"] for row in rows
                 if row["record_type"] == "neighbor"}
    with tempfile.TemporaryDirectory(prefix="locuskit-direct-hits-") as directory:
        try:
            edges, selected, hits = reciprocal_hits(diamond, cohort / "yeast/proteins.faa",
                                                    neighbors, set(rename), Path(directory))
        except subprocess.TimeoutExpired:
            return {"family": family, "status": "timeout"}
        except subprocess.CalledProcessError as error:
            return {"family": family, "status": "failed", "returncode": error.returncode}
    outgroups = set(case["outgroups"])
    baseline = copy_links(context, mapping, rename, outgroups)[0]
    candidate = direct_links(rows, mapping, rename, outgroups, edges, selected)
    labels = {pair(a, b): different for a, b, different in case["reference"]}
    return {"family": family, "status": "success", "wall_seconds": time.monotonic() - start,
            "baseline": [[*p, d, labels.get(p)] for p, d in sorted(baseline.items())],
            "candidate": [[*p, d, labels.get(p)] for p, d in sorted(candidate.items())],
            "selected": len(selected), "direct_hits": hits}


def summarize(rows):
    summary = Counter(row["status"] for row in rows)
    for row in rows:
        if row["status"] != "success":
            continue
        baseline = {(a, b): (value, label) for a, b, value, label in row["baseline"]}
        candidate = {(a, b): (value, label) for a, b, value, label in row["candidate"]}
        newly_correct = 0
        for key, (different, truth) in candidate.items():
            tag = "different" if different else "same"
            outcome = "unlabeled" if truth is None else "correct" if truth == different else "wrong"
            summary[f"{tag}_{outcome}"] += 1
            newly_correct += key not in baseline and truth is not None and truth == different
            summary["retained_different_correct"] += (
                different and truth is True and baseline.get(key) == (True, True))
        summary["newly_correct"] += newly_correct
        summary["families_with_new_correct"] += newly_correct > 0
        summary["candidate_families"] += bool(candidate)
    return dict(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("diamond", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = json.loads((args.cohort / "manifest.json").read_text())["cases"]
    records = {row["family"]: row["context"] for row in map(
        json.loads, (args.cohort / "results.jsonl").read_text().splitlines())}
    if len(cases) != 158 or len(records) != 158:
        raise ValueError("Unexpected real cohort inventory")
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(case_run, ((args.cohort, args.diamond.resolve(), c,
                                        records[c["family"]]) for c in cases)))
    summary = summarize(rows)
    args.output.write_text(json.dumps({"summary": summary, "rows": rows}) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
