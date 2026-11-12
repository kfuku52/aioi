"""Compare copy links when only single-locus groups can support a pairing."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import time

from compare_copy_links import copy_links_from_rows, pair
from mask_one_neighbor import compare


def json_gz(path):
    with gzip.open(path, "rt") as stream:
        return json.load(stream)


def evaluate(context, family, digest, mapping, rename, outgroups, labels, archived):
    start = time.monotonic()
    data = context.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Frozen context changed for {family}")
    rows = list(csv.DictReader(data.decode().splitlines(), delimiter="\t"))
    original, original_usable = copy_links_from_rows(rows, mapping, rename, outgroups)
    expected = {pair(a, b): call for a, b, call, _ in archived}
    if original != expected:
        raise ValueError(f"Archived baseline changed for {family}")
    filtered, filtered_usable = copy_links_from_rows(rows, mapping, rename, outgroups,
                                                     unique_positive_anchors=True)
    if original_usable != filtered_usable:
        raise ValueError(f"Candidate changed pair eligibility for {family}")
    if time.monotonic() - start > 180:
        raise TimeoutError(f"Context budget exceeded for {family}")
    observations = defaultdict(set)
    for row in rows:
        neighbor = row["neighbor_id"]
        group = row["group_id"]
        if row["record_type"] == "neighbor" and neighbor not in rename and group:
            observations[row["focal_id"], group].add(neighbor)
    correct = {edge for edge, value in original.items() if labels.get(edge) == value}
    wrong = {edge for edge, value in original.items() if edge in labels and labels[edge] != value}
    return {
        "family": family, "status": "success", "context_sha256": digest,
        "usable_species": original_usable,
        "repeated_window_groups": sum(len(loci) > 1 for loci in observations.values()),
        "baseline": compare(original, original, labels), "candidate": compare(original, filtered, labels),
        "wrong_baseline_edges_removed": sum(filtered.get(edge) != original[edge] for edge in wrong),
        "baseline_correct": {str(kind): sum(original[edge] == kind for edge in correct)
                             for kind in (False, True)},
        "baseline_correct_retained": {str(kind): sum(original[edge] == filtered.get(edge) == kind
                                                      for edge in correct) for kind in (False, True)},
        "candidate_links": [[*edge, call, labels.get(edge)] for edge, call in sorted(filtered.items())],
    }


def audit_yeast(root, archived):
    cases = json.loads((root / "manifest.json").read_text())["cases"]
    statuses = {r["family"]: r["context"] for r in map(json.loads, (root / "results.jsonl").read_text().splitlines())}
    baseline = {r["family"]: r["links"] for r in archived["yeast"]["rows"]}
    for case in cases:
        family = case["family"]
        if statuses[family]["status"] != "success":
            raise ValueError(f"Original run did not complete for {family}")
        mapping = json.loads((root / "inputs" / family / "mapping.json").read_text())
        rename = {old: new for new, old in case["genes"].items()}
        labels = {pair(a, b): truth for a, b, truth in case["reference"]}
        yield evaluate(root / "results" / family / "context/context.tsv", family,
                       statuses[family]["context_sha256"], mapping, rename, set(case["outgroups"]),
                       labels, baseline[family])


def audit_simulation(root, archived, arm):
    for row in archived["rows"]:
        case, baseline = row["case"], row[arm]
        inputs = root / str(row["batch"]) / "inputs" / case["family"]
        mapping = json.loads((inputs / "mapping.json").read_text())
        truth = {pair(a, b) for left, right in case["truth_D"] for a, b in product(left, right)}
        labels = {pair(a, b): pair(a, b) in truth for a, b in product(mapping, repeat=2)
                  if mapping[a] != mapping[b]}
        context = inputs / ("context.tsv" if arm == "original" else "degraded-context.tsv")
        yield evaluate(context, f"{row['batch']}/{case['family']}", baseline["context_sha256"], mapping,
                       {gene: gene for gene in mapping}, set(), labels, baseline["evidence"]["copy_links"])


def summarize(rows):
    totals = {key: Counter() for key in ("baseline", "candidate", "baseline_correct", "baseline_correct_retained")}
    for row in rows:
        for key, values in totals.items():
            values.update(row[key])
    return totals | {
        "statuses": dict(Counter(row["status"] for row in rows)),
        "families_with_repeats": sum(row["repeated_window_groups"] > 0 for row in rows),
        "repeated_window_groups": sum(row["repeated_window_groups"] for row in rows),
        "changed_families": sum(any(row["candidate"][key] for key in ("added", "removed", "flipped"))
                                for row in rows),
        "families_with_removed_baseline_errors": sum(row["wrong_baseline_edges_removed"] > 0 for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("yeast", "simulation", "evidence", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    yeast_evidence = args.evidence / "copy-links.json.gz"
    sim_evidence = args.evidence / "copy-links-confirmation.json.gz"
    simulation = json_gz(sim_evidence)
    groups = {"yeast": list(audit_yeast(args.yeast, json_gz(yeast_evidence)))}
    for arm in ("original", "degraded"):
        groups[arm] = list(audit_simulation(args.simulation, simulation, arm))
    if tuple(map(len, groups.values())) != (158, 120, 120):
        raise ValueError("Unexpected panel sizes")
    summary = {name: summarize(rows) for name, rows in groups.items()}
    result = {"summary": summary, "rows": groups, "inputs_sha256": {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (yeast_evidence, sim_evidence)}}
    args.output.write_bytes(gzip.compress((json.dumps(result, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
