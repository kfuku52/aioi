"""Compare the returned trees, representative histories and scores."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generax"))
from event_accuracy import native_events, tree_clades


def read(path):
    return json.loads(path.read_text())


def scientific_output(record):
    document = record["outputs"]["reconciliation_document"]
    trees = {t["id"]: frozenset(tree_clades(t).values()) for t in document["trees"]}
    calls = native_events(document)
    events = document["reconciliations"][0]["events"]
    # Ignore assigned event IDs and support. Keep species and lineage IDs,
    # the event type, both daughters, and annotations for unary events.
    exact_history = Counter(
        json.dumps(
            {k: v for k, v in e.items() if k not in ("id", "support")}, sort_keys=True
        )
        for e in events
    )
    return trees, {k: Counter(v) for k, v in calls.items()}, exact_history


p = argparse.ArgumentParser(description=__doc__)
p.add_argument("original", type=Path)
p.add_argument("candidate", type=Path)
p.add_argument("output", type=Path)
a = p.parse_args()
summary = {}
rows = [
    json.loads(line) for line in (a.candidate / "rows.jsonl").read_text().splitlines()
]
assert len(rows) == 336
rows = [
    r
    for r in rows
    if r["family"]
    not in {"gamma-000", "free-002", "free_invariant-004", "free_invariant-005"}
]
for model in ("R4", "R4+I"):
    out = []
    for row in rows:
        family = row["family"]
        tail = Path(family) / "search" / model / "aioi.run.json"
        before, after = (
            base / "runs" / tail for base in (a.original / "simulation", a.candidate)
        )
        if not before.exists() or not after.exists():
            continue
        records = (read(before), read(after))
        delta = (
            records[1]["scores"]["objective_value"]
            - records[0]["scores"]["objective_value"]
        )
        one = {
            "family": family,
            "statuses": [r["status"] for r in records],
            "objective_delta": delta,
            "stop_reasons": [r["search"]["stop_reason"] for r in records],
        }
        if all(r.get("outputs", {}).get("reconciliation_document") for r in records):
            old, new = (scientific_output(r) for r in records)
            one["same_G"] = old[0]["G"] == new[0]["G"]
            one["same_H"] = old[0]["H"] == new[0]["H"]
            one["same_events"] = old[1] == new[1]
            one["same_reconciliation"] = old[2] == new[2]
        out.append(one)
    matched = [r for r in out if r["statuses"] == ["success", "success"]]
    rescued = [r for r in out if r["statuses"] == ["budget_exhausted", "success"]]
    summary[model] = {
        "joint_success": len(matched),
        "joint_success_exact": {
            k: sum(r.get(k, False) for r in matched)
            for k in ("same_G", "same_H", "same_events", "same_reconciliation")
        },
        "rescued_with_previous_output": len(rescued),
        "rescued_delta_min": min((r["objective_delta"] for r in rescued), default=None),
        "rescued_delta_below_minus_0.01": sum(
            r["objective_delta"] < -0.01 for r in rescued
        ),
        "rows": out,
    }
a.output.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
