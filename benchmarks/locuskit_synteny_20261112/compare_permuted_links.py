"""Compare copy-specific neighborhood matches with a within-family null."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
from itertools import combinations
import json
from pathlib import Path
import random
import time

from compare_copy_links import copy_links, pair


PERMUTATIONS = 255


def observations(context, mapping, rename, outgroups):
    placements = defaultdict(list)
    labels = {}
    neighbors = defaultdict(set)
    orientation = {}
    with context.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            focal = rename[row["focal_id"]]
            if row["record_type"] == "focal":
                if row["status"] == "observed":
                    orientation[focal] = row["strand"]
                continue
            neighbor = row["neighbor_id"]
            neighbors[focal].add(neighbor)
            if not row["group_id"] or neighbor in rename or row["strand"] not in {"+", "-"}:
                continue
            key = row["species_id"], row["strand"], neighbor
            if labels.setdefault(key, row["group_id"]) != row["group_id"]:
                raise ValueError(f"Inconsistent homology for {key}")
            side = 1 if int(row["offset"]) > 0 else -1
            placements[focal].append((key, side))
    species = defaultdict(list)
    for gene, taxon in sorted(mapping.items()):
        if gene not in outgroups:
            species[taxon].append(gene)
    physical = {gene: name for name, gene in rename.items()}
    eligible = []
    for genes in species.values():
        if len(genes) != 2 or any(orientation.get(g) not in {"+", "-"} for g in genes):
            continue
        a, b = genes
        if neighbors[a] & neighbors[b] or physical[a] in neighbors[b] or physical[b] in neighbors[a]:
            continue
        if all({side for _, side in placements[g]} == {-1, 1} for g in genes):
            eligible.append((a, b))
    return eligible, labels, placements, orientation


def copy_specific_windows(pairs, labels, positions, orientations):
    signatures = {}
    for a, b in pairs:
        counts = Counter(labels[key] for gene in (a, b) for key, _ in positions[gene])
        for gene in (a, b):
            signatures[gene] = {(labels[key], side, key[1] == orientations[gene])
                                for key, side in positions[gene] if counts[labels[key]] == 1}
    return signatures


def orientation_score(signatures, a, a_other, b, b_other):
    left = signatures[a] & signatures[b]
    right = signatures[a_other] & signatures[b_other]
    union = left | right
    if not left or not right or {side for _, side, _ in union} != {-1, 1}:
        return 0
    return len({group for group, _, _ in union})


def score_differences(pairs, labels, positions, orientations):
    signatures = copy_specific_windows(pairs, labels, positions, orientations)
    return [orientation_score(signatures, a, a_other, b, b_other) -
            orientation_score(signatures, a, a_other, b_other, b)
            for (a, a_other), (b, b_other) in combinations(pairs, 2)]


def permuted_links(context, mapping, rename, outgroups, rng, deadline):
    pairs, labels, positions, orientations = observations(context, mapping, rename, outgroups)
    deltas = score_differences(pairs, labels, positions, orientations)
    if not deltas or not any(deltas):
        return {}, {"quartets": len(deltas), "candidates": 0, "tests": [], "conflicts": 0}
    partitions = defaultdict(list)
    for key in sorted(labels):
        partitions[key[:2]].append(key)
    null = []
    for _ in range(PERMUTATIONS):
        if time.monotonic() > deadline:
            raise TimeoutError
        reassigned = {}
        for keys in partitions.values():
            groups = [labels[key] for key in keys]
            rng.shuffle(groups)
            reassigned.update(zip(keys, groups, strict=True))
        result = score_differences(pairs, reassigned, positions, orientations)
        null.append(max(map(abs, result)))
    tests = []
    votes = defaultdict(set)
    for (first, second), difference in zip(combinations(pairs, 2), deltas, strict=True):
        if difference == 0:
            continue
        pvalue = (1 + sum(value >= abs(difference) for value in null)) / (PERMUTATIONS + 1)
        tests.append({"quartet": [*first, *second], "difference": difference, "p": pvalue})
        if pvalue > 0.05:
            continue
        a, a_other = first
        b, b_other = second if difference > 0 else second[::-1]
        for x, y, different in [(a, b, False), (a_other, b_other, False),
                                (a, b_other, True), (a_other, b, True)]:
            votes[pair(x, y)].add(different)
    return ({key: next(iter(values)) for key, values in votes.items() if len(values) == 1},
            {"quartets": len(deltas), "candidates": len(tests), "tests": tests,
             "null_maxima": dict(Counter(null)),
             "conflicts": sum(len(values) > 1 for values in votes.values())})


def case_run(cohort, case, record):
    family = case["family"]
    start = time.monotonic()
    cpu = time.process_time()
    context = cohort / "results" / family / "context/context.tsv"
    if not context.is_file():
        return {"family": family, "status": "missing"}
    digest = hashlib.sha256(context.read_bytes()).hexdigest()
    if record["status"] != "success" or digest != record["context_sha256"]:
        return {"family": family, "status": "invalid_baseline"}
    mapping = json.loads((cohort / "inputs" / family / "mapping.json").read_text())
    rename = {original: gene for gene, original in case["genes"].items()}
    outgroups = set(case["outgroups"])
    labels = {pair(a, b): truth for a, b, truth in case["reference"]}
    baseline, _ = copy_links(context, mapping, rename, outgroups)
    seed = int.from_bytes(hashlib.sha256(f"synteny-null:{family}".encode()).digest()[:8], "big")
    try:
        candidate, diagnostic = permuted_links(context, mapping, rename, outgroups,
                                               random.Random(seed), start + 180)
    except TimeoutError:
        return {"family": family, "status": "timeout"}

    def describe(predictions):
        return [[*edge, value, labels.get(edge)] for edge, value in sorted(predictions.items())]

    return {"family": family, "status": "success", "baseline": describe(baseline),
            "candidate": describe(candidate), "diagnostics": diagnostic,
            "wall_s": time.monotonic() - start, "cpu_s": time.process_time() - cpu}


def summarize(rows):
    counts = Counter()
    for row in rows:
        if row["status"] != "success":
            continue
        diagnostics = row["diagnostics"]
        counts["comparable_families"] += bool(diagnostics["quartets"])
        counts["positive_difference_families"] += bool(diagnostics["candidates"])
        counts["candidate_families"] += bool(row["candidate"])
        counts["quartets"] += diagnostics["quartets"]
        counts["candidate_quartets"] += diagnostics["candidates"]
        counts["passing_quartets"] += sum(t["p"] <= 0.05 for t in diagnostics["tests"])
        counts["conflicts"] += diagnostics["conflicts"]
        correct = {}
        for arm in ("baseline", "candidate"):
            correct[arm] = {(a, b) for a, b, pred, truth in row[arm] if pred == truth}
            counts[f"{arm}_correct"] += len(correct[arm])
            counts[f"{arm}_wrong"] += sum(truth is not None and pred != truth
                                         for _, _, pred, truth in row[arm])
            counts[f"{arm}_unlabeled"] += sum(truth is None for _, _, _, truth in row[arm])
        counts["families_added_correct"] += bool(correct["candidate"] - correct["baseline"])
        counts["families_lost_correct"] += bool(correct["baseline"] - correct["candidate"])
    return {"statuses": dict(Counter(row["status"] for row in rows)), "totals": dict(counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = json.loads((args.cohort / "manifest.json").read_text())["cases"]
    records = {row["family"]: row["context"] for row in map(
        json.loads, (args.cohort / "results.jsonl").read_text().splitlines())}
    if len(cases) != 158 or {case["family"] for case in cases} != records.keys():
        raise ValueError("Wrong frozen yeast inventory")
    rows = [case_run(args.cohort, case, records[case["family"]]) for case in cases]
    summary = summarize(rows)
    result = {"summary": summary, "rows": rows, "permutations": PERMUTATIONS}
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(),
                                          mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
