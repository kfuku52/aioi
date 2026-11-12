"""Check same-copy evidence when the focal gene reverses orientation."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path


def pair(a, b):
    return tuple(sorted((a, b)))


def compare_context(path, mapping, rename, outgroups=(), inverted=None):
    rows = list(csv.DictReader(path.read_text().splitlines(), delimiter="\t"))
    focal_strands = {rename[row["focal_id"]]: row["strand"] for row in rows
                     if row["record_type"] == "focal" and row["status"] == "observed"}
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        gene = rename[row["focal_id"]]
        if (row["record_type"] != "neighbor" or gene in outgroups or gene not in focal_strands
                or row["neighbor_id"] in rename or not row["group_id"]):
            continue
        side = 1 if int(row["offset"]) > 0 else -1
        strand = row["strand"]
        relative = (1 if strand == focal_strands[gene] else -1) if strand in {"+", "-"} else 0
        if gene == inverted:
            side, relative = -side, -relative
        groups[gene][row["group_id"]].append((side, relative))

    complete = {}
    for gene, profile in groups.items():
        sides = {side: {group for group, entries in profile.items()
                        if any(offset == side for offset, _ in entries)} for side in (-1, 1)}
        if min(map(len, sides.values())) >= 2:
            complete[gene] = sides
    parallel, reverse = set(), set()
    for a, b in combinations(sorted(complete), 2):
        if mapping[a] == mapping[b]:
            continue
        if all(complete[a][side] & complete[b][side] for side in (-1, 1)):
            parallel.add((a, b))
            continue
        reversed_sides = set()
        for group in groups[a].keys() & groups[b].keys():
            if len(groups[a][group]) == len(groups[b][group]) == 1:
                (x,), (y,) = groups[a][group], groups[b][group]
                if x[0] == -y[0] and x[1] != 0 and x[1] == -y[1]:
                    reversed_sides.add(x[0])
        if reversed_sides == {-1, 1}:
            reverse.add((a, b))
    return parallel, reverse


def verified(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Context hash differs: {path}")
    return path


def real(cohort):
    cases = json.loads((cohort / "manifest.json").read_text())["cases"]
    records = {row["family"]: row["context"] for row in map(
        json.loads, (cohort / "results.jsonl").read_text().splitlines())}
    if len(cases) != 158 or len(records) != 158:
        raise ValueError("Unexpected real cohort inventory")
    for case in cases:
        family = case["family"]
        mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
        context = verified(cohort / "results" / family / "context/context.tsv",
                           records[family]["context_sha256"])
        rename = {source: g for g, source in case["genes"].items()}
        baseline, added = compare_context(context, mapping, rename, case["outgroups"])
        labels = {pair(a, b): different for a, b, different in case["reference"]}
        yield {"family": family, "baseline": len(baseline), "new": len(added),
               "baseline_labeled": [[*p, labels[p]] for p in sorted(baseline & labels.keys())],
               "new_labeled": [[*p, labels[p]] for p in sorted(added & labels.keys())]}


def synthetic(cohort):
    rows = json.loads((cohort / "evidence.json").read_text())["rows"]
    rows = [row for row in rows if row["batch"] == 0]
    if len(rows) != 60:
        raise ValueError("Unexpected simulated cohort inventory")
    for row in rows:
        case = row["case"]
        folder = cohort / "0" / "inputs" / case["family"]
        mapping = json.loads((folder / "mapping.json").read_text())
        context = verified(folder / "context.tsv", row["original"]["context_sha256"])
        rename = {g: g for g in mapping}
        before, _ = compare_context(context, mapping, rename)
        after, added = compare_context(context, mapping, rename, inverted=min(mapping))
        different = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
        lost = (before - after) - different
        yield {"family": case["family"], "lost_true": len(lost),
               "recovered": len(lost & added), "added_false": len(added & different),
               "added_false_beyond_unflipped": len((added - before) & different)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("yeast", type=Path)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    yeast, simulation = list(real(args.yeast)), list(synthetic(args.simulation))
    real_total = Counter()
    for row in yeast:
        labels = [different for _, _, different in row["new_labeled"]]
        real_total.update({"new": row["new"], "new_true": labels.count(False),
                           "new_false": labels.count(True), "true_families": False in labels})
    sim_total = Counter()
    for row in simulation:
        sim_total.update({k: v for k, v in row.items() if k != "family"})
    summary = {"yeast": dict(real_total), "simulation": dict(sim_total)}
    args.output.write_text(json.dumps({"summary": summary, "yeast": yeast, "simulation": simulation}) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
