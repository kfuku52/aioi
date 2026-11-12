"""Compare completed standing runs for the short-distance numerical repair."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(directory):
    items = read(directory / "results.json")
    keyed = {(row["dataset"], row["method"], row["repetition"]): row for row in items}
    if len(keyed) != len(items):
        raise ValueError("Duplicate standing comparison row")
    return keyed


def compare(baseline, candidate):
    first, second = (read(p / "protocol.json") for p in (baseline, candidate))
    assert first["config"] == second["config"] and first["datasets"] == second["datasets"]
    old, new = map(records, (baseline, candidate))
    assert old.keys() == new.keys()
    summary = {"rows": len(new), "methods": {}, "changes": [], "native_state_changes": []}
    for key in old:
        a, b = old[key], new[key]
        fields = [name for name in ("status", "metrics", "tree_sha256", "objective", "counted_evaluations")
                  if a.get(name) != b.get(name)]
        if fields:
            summary["changes"].append({"key": key, "fields": fields})
        if not key[1].startswith("aioi_") or a["status"] != "success" or b["status"] != "success":
            continue
        folders = [Path(row["folder"]) for row in (a, b)]
        docs = [read(folder / "aioi.run.json") for folder in folders]
        fields = [name for name in ("model", "scores", "search", "reconciliation_state_sha256")
                  if docs[0].get(name) != docs[1].get(name)]
        if sha(folders[0] / "aioi.search.jsonl") != sha(folders[1] / "aioi.search.jsonl"):
            fields.append("trace")
        if fields:
            summary["native_state_changes"].append({"key": key, "fields": fields})
    for method in sorted({key[1] for key in new}):
        a = [row for row in old.values() if row["method"] == method]
        b = [new[key] for key in old if key[1] == method]
        complete = [(x, y) for x, y in zip(a, b, strict=True) if x["status"] == y["status"] == "success"]
        row = {"baseline": dict(Counter(x["status"] for x in a)), "candidate": dict(Counter(y["status"] for y in b)),
               "baseline_reused": sum(x["reused"] for x in a), "candidate_reused": sum(y["reused"] for y in b)}
        for field in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes"):
            ratios = [y[field] / x[field] for x, y in complete if x.get(field) and y.get(field)]
            row["median_ratio_" + field] = statistics.median(ratios) if ratios else None
        summary["methods"][method] = row
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compare(args.baseline, args.candidate)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
