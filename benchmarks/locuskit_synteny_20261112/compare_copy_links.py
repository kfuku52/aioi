"""Check evidence from matched copies in two species without fitting a tree."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path


def pair(a, b):
    return tuple(sorted((a, b)))


def copy_links(context, mapping, rename, outgroups):
    species = defaultdict(list)
    for gene, taxon in sorted(mapping.items()):
        if gene not in outgroups:
            species[taxon].append(gene)
    groups = {g: (set(), set()) for g in mapping}
    neighbors = defaultdict(set)
    observed = set()
    with context.open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            gene = rename[row["focal_id"]]
            if row["record_type"] == "focal":
                if row["status"] == "observed":
                    observed.add(gene)
            else:
                neighbor = row["neighbor_id"]
                neighbors[gene].add(neighbor)
                if row["group_id"] and neighbor not in rename:
                    groups[gene][int(int(row["offset"]) > 0)].add(row["group_id"])
    physical = {new: old for old, new in rename.items()}
    usable = []
    for genes in species.values():
        if len(genes) != 2 or not set(genes) <= observed:
            continue
        a, b = genes
        if (min(map(len, groups[a] + groups[b])) < 2
                or neighbors[a] & neighbors[b]
                or physical[a] in neighbors[b] or physical[b] in neighbors[a]):
            continue
        usable.append(genes)

    def supports(a, b, a_other, b_other):
        other = set.union(*groups[a_other], *groups[b_other])
        return all((x & y) - other for x, y in zip(groups[a], groups[b], strict=True))

    votes = defaultdict(set)
    for (a, a_other), (b, b_other) in combinations(usable, 2):
        straight = supports(a, b, a_other, b_other) and supports(b_other, a_other, b, a)
        crossed = supports(a, b_other, a_other, b) and supports(a_other, b, a, b_other)
        if straight != crossed:
            votes[pair(a, b)].add(not straight)
            votes[pair(a_other, b_other)].add(not straight)
            votes[pair(a, b_other)].add(straight)
            votes[pair(a_other, b)].add(straight)
    return {p: next(iter(v)) for p, v in votes.items() if len(v) == 1}, len(usable)


def audit(cohort, synthetic):
    cases = json.loads((cohort / "manifest.json").read_text())["cases"]
    records = {}
    for line in (cohort / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["family"] in records:
            raise ValueError(f"Duplicate context {row['family']}")
        records[row["family"]] = row["context"]
    rows = []
    totals = defaultdict(Counter)
    for case in cases:
        if synthetic and not ("truth_D" in case and case["mode"] == "full"):
            continue
        family = case["family"]
        record = records[family]
        mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
        rename = ({g: g for g in mapping} if synthetic
                  else {source: g for g, source in case["genes"].items()})
        if synthetic:
            truth = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
            labels = {pair(a, b): pair(a, b) in truth for a, b in combinations(mapping, 2)
                      if mapping[a] != mapping[b]}
        else:
            labels = {pair(a, b): different for a, b, different in case["reference"]}
        context = cohort / "results" / family / "context/context.tsv"
        if record["status"] != "success" or (
            hashlib.sha256(context.read_bytes()).hexdigest() != record["context_sha256"]
        ):
            raise ValueError(f"Unverified context {family}")
        predicted, usable = copy_links(context, mapping, rename, set(case.get("outgroups", ())))
        anchor = record["anchor"]
        baseline = {pair(*anchor[:2]): anchor[2] == "D"} if anchor else {}
        rows.append({"family": family, "usable_species": usable, "labels": len(labels),
                     "links": [[*key, different, labels.get(key)]
                               for key, different in sorted(predicted.items())]})
        for arm, calls in (("copy_links", predicted), ("single_anchor", baseline)):
            totals[arm]["families"] += 1
            totals[arm]["families_with_calls"] += bool(calls)
            totals[arm]["calls"] += len(calls)
            totals[arm]["labeled_available"] += len(labels)
            totals[arm]["labeled_abstained"] += len(labels.keys() - calls.keys())
            totals[arm]["labeled_families_with_calls"] += bool(calls.keys() & labels.keys())
            for key, value in calls.items():
                label = "different" if value else "same"
                outcome = ("unlabeled" if key not in labels
                           else "correct" if labels[key] == value else "wrong")
                totals[arm][f"{label}_{outcome}"] += 1
    if len(rows) != (60 if synthetic else 158):
        raise ValueError("Incorrect cohort size")
    return {"totals": totals, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("synthetic", type=Path)
    parser.add_argument("yeast", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = {"synthetic": audit(args.synthetic, True), "yeast": audit(args.yeast, False)}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({cohort: r["totals"] for cohort, r in result.items()}, indent=2))


if __name__ == "__main__":
    main()
