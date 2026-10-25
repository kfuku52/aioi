#!/usr/bin/env python3
"""Pair every planned input and report RF separately from objective gains."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import statistics


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    assert not args.output.exists(), "Preserve earlier comparisons"
    panels = [read(p / "results.json") for p in (args.before, args.after)]
    groups = [{(r["dataset"], r["method"], r["repetition"]): r for r in rows} for rows in panels]
    assert len(groups[0]) == len(panels[0]) and len(groups[1]) == len(panels[1])
    assert groups[0].keys() == groups[1].keys()
    pairs, methods = [], {}
    for key in sorted(groups[0]):
        a, b = [g[key] for g in groups]
        assert a["family"] == b["family"]
        pair = dict(dataset=key[0], method=key[1], repetition=key[2], family=a["family"],
                    before_status=a["status"], after_status=b["status"], both_outputs=False,
                    before_key=a.get("key"), after_key=b.get("key"))
        if a.get("metrics") is not None and b.get("metrics") is not None:
            pair.update(both_outputs=True, rf_delta=b["metrics"]["unrooted_rf_normalized"] - a["metrics"]["unrooted_rf_normalized"],
                        rooted_rf_delta=b["metrics"]["rooted_rf_normalized"] - a["metrics"]["rooted_rf_normalized"])
            if key[1].startswith("aioi"):
                runs = [read(Path(r["folder"]) / "aioi.run.json") for r in (a, b)]
                pair["objective_delta"] = runs[1]["scores"]["objective_value"] - runs[0]["scores"]["objective_value"]
                pair["evaluations_delta"] = b["counted_evaluations"] - a["counted_evaluations"]
        pairs.append(pair)
    for method in sorted({p["method"] for p in pairs}):
        selected = [p for p in pairs if p["method"] == method]
        family = defaultdict(list)
        for p in selected:
            if p["both_outputs"]:
                family[p["family"]].append(p["rf_delta"])
        means = [statistics.mean(v) for v in family.values()]
        rng = random.Random(2026102520)
        boot = sorted(statistics.mean(rng.choices(means, k=len(means))) for _ in range(5000)) if means else []
        methods[method] = dict(planned=len(selected), paired_outputs=sum(p["both_outputs"] for p in selected),
            families=len(means), before_statuses=dict(Counter(p["before_status"] for p in selected)),
            after_statuses=dict(Counter(p["after_status"] for p in selected)),
            family_mean_rf_delta=statistics.mean(means) if means else None,
            exploratory_family_bootstrap_95=[boot[125], boot[4874]] if boot else None,
            RF_improved=sum(p.get("rf_delta", 0) < -1e-12 for p in selected),
            RF_worse=sum(p.get("rf_delta", 0) > 1e-12 for p in selected),
            RF_same=sum(p["both_outputs"] and abs(p["rf_delta"]) <= 1e-12 for p in selected),
            objective_improved=sum(p.get("objective_delta", 0) > 1e-7 for p in selected),
            objective_worse=sum(p.get("objective_delta", 0) < -1e-7 for p in selected))
    native = [m for m in methods if m.startswith("aioi")]
    complete = all(methods[m]["after_statuses"] == {"success": methods[m]["planned"]} and
                   methods[m]["paired_outputs"] == methods[m]["planned"] for m in native)
    gate = complete and all(methods[m]["family_mean_rf_delta"] <= 1e-12 for m in native) and any(
        methods[m]["family_mean_rf_delta"] < -1e-12 for m in native)
    result = dict(methods=methods, pairs=pairs, registered_accuracy_gate_pass=gate,
        planned=len(pairs), bootstrap_seed=2026102520, bootstrap_replicates=5000,
        interpretation="After-minus-before RF: negative is better. Exploratory intervals, no multiplicity adjustment. Higher objective alone is not improved true-tree accuracy.")
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "pairs"}, indent=2))


if __name__ == "__main__":
    main()
