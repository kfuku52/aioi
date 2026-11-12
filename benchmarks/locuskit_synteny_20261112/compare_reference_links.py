"""Test a two-copy reference for cross-species copy assignments."""

import argparse
import hashlib
import json
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from compare_copy_links import copy_links, pair


def compare(case, context, mapping_path, expected_hash, synthetic):
    if hashlib.sha256(context.read_bytes()).hexdigest() != expected_hash:
        raise ValueError(f"Unverified context for {case['family']}")
    mapping = json.loads(mapping_path.read_text())
    outgroups = set(case.get("outgroups", ()))
    if synthetic:
        rename = {g: g for g in mapping}
        truth = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
        labels = {pair(a, b): pair(a, b) in truth for a, b in combinations(mapping, 2)
                  if mapping[a] != mapping[b]}
        recipient = {g for event in case["truth_T"] for g in event["genes"]}
    else:
        rename = {source: g for g, source in case["genes"].items()}
        labels = {pair(a, b): d for a, b, d in case["reference"]}
        recipient = set()
    baseline, references = copy_links(context, mapping, rename, outgroups)
    candidate, _ = copy_links(context, mapping, rename, outgroups, allow_single_copy_queries=True)
    return {"family": case["family"], "seed": case.get("seed"), "references": references,
            "labels": len(labels), "context_sha256": expected_hash,
            **{key: [[*p, d, labels.get(p), bool(recipient.intersection(p))]
                     for p, d in sorted(calls.items())]
               for key, calls in (("baseline", baseline), ("candidate", candidate))}}


def yeast_rows(root):
    cases = json.loads((root / "manifest.json").read_text())["cases"]
    contexts = {row["family"]: row["context"] for row in map(
        json.loads, (root / "results.jsonl").read_text().splitlines())}
    if len(cases) != 158 or len(contexts) != 158:
        raise ValueError("Unexpected yeast cohort inventory")
    for case in cases:
        name = case["family"]
        yield compare(case, root / "results" / name / "context/context.tsv",
                      root / "inputs" / name / "mapping.json", contexts[name]["context_sha256"], False)


def sim_rows(root):
    rows = json.loads((root / "evidence.json").read_text())["rows"]
    if len(rows) != 120 or len({row["case"]["seed"] for row in rows}) != 120:
        raise ValueError("Unexpected simulation cohort inventory")
    for row in rows:
        case = row["case"]
        family = root / str(row["batch"]) / "inputs" / case["family"]
        yield compare(case, family / "context.tsv", family / "mapping.json",
                      row["original"]["context_sha256"], True)


def summarize(rows):
    total = Counter(families=len(rows))
    for row in rows:
        baseline_pairs = {(a, b) for a, b, _, _, _ in row["baseline"]}
        added = sum((a, b) not in baseline_pairs and truth is not None and value == truth
                    for a, b, value, truth, _ in row["candidate"])
        total["new_correct"] += added
        total["families_with_new_correct"] += bool(added)
        for arm in ("baseline", "candidate"):
            totals = Counter()
            for _, _, value, label, recipient in row[arm]:
                group = "different" if value else "same"
                outcome = "unlabeled" if label is None else "correct" if value == label else "wrong"
                totals[group, outcome] += 1
                if value and label is False and recipient:
                    total[f"{arm}_different_wrong_recipient"] += 1
            total[f"{arm}_families_called"] += bool(totals)
            labeled = 0
            for group in ("different", "same"):
                for outcome in ("unlabeled", "correct", "wrong"):
                    total[f"{arm}_{group}_{outcome}"] += totals[group, outcome]
                available = totals[group, "correct"] + totals[group, "wrong"]
                total[f"{arm}_{group}_families_labeled"] += bool(available)
                labeled += available
            total[f"{arm}_labeled_abstained"] += row["labels"] - labeled
    return dict(total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("yeast", type=Path)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cohorts = {"yeast": list(yeast_rows(args.yeast)), "simulation": list(sim_rows(args.simulation))}
    summary = {name: summarize(rows) for name, rows in cohorts.items()}
    args.output.write_text(json.dumps({"summary": summary, "cohorts": cohorts}) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
