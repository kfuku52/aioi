import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("original", type=Path)
p.add_argument("candidate", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--preview", action="store_true")
a = p.parse_args()


def rows(path):
    return {r["family"]: r for r in map(json.loads, path.read_text().splitlines())}


old = rows(a.original / "simulation/rows.jsonl")
new = rows(a.candidate / "rows.jsonl")
assert set(new) <= set(old)
assert a.preview or len(new) == 336
# The four profiling inputs remain in the archived executions and outside
# the accuracy comparison.
profiled_families = {
    "gamma-000",
    "free-002",
    "free_invariant-004",
    "free_invariant-005",
}
new = {
    family: record for family, record in new.items() if family not in profiled_families
}
arms = ("R4", "R4+I")


def delta_report(delta):
    delta = np.asarray(delta, dtype=float)
    if not len(delta):
        return None
    idx = np.random.default_rng(915031303).integers(len(delta), size=(5000, len(delta)))
    return {
        "mean": float(delta.mean()),
        "median": float(np.median(delta)),
        "ci95": np.quantile(delta[idx].mean(axis=1), [0.025, 0.975]).tolist(),
        "min": float(delta.min()),
        "max": float(delta.max()),
    }


def event_report(before, after, key, kind):
    left = np.array([r[key] for r in before])
    right = np.array([r[key] for r in after])

    def score(v):
        tp, fp, fn = np.moveaxis(v, -1, 0)
        num, den = (2 * tp, 2 * tp + fp + fn) if kind == "F1" else (tp, tp + fn)
        return np.divide(num, den, out=np.full(np.shape(tp), np.nan), where=den > 0)

    ids = np.random.default_rng(915031303).integers(len(left), size=(5000, len(left)))
    raw_a, raw_b = left.sum(axis=0), right.sum(axis=0)
    before_score, after_score = float(score(raw_a)), float(score(raw_b))
    draws = score(right[ids].sum(axis=1)) - score(left[ids].sum(axis=1))
    draws = draws[np.isfinite(draws)]
    return {
        "baseline_counts": raw_a.tolist(),
        "candidate_counts": raw_b.tolist(),
        "baseline": before_score if np.isfinite(before_score) else None,
        "candidate": after_score if np.isfinite(after_score) else None,
        "delta": after_score - before_score
        if np.isfinite(after_score - before_score)
        else None,
        "ci95": np.quantile(draws, [0.025, 0.975]).tolist() if len(draws) else None,
    }


def summarize(selected, model):
    before, after = (
        [r[model] for r in [arm[f]["search"] for f in selected]] for arm in (old, new)
    )
    joint = [
        i
        for i, (x, y) in enumerate(zip(before, after))
        if x["status"] == y["status"] == "success"
    ]
    base_good = [before[i] for i in joint]
    candidate_good = [after[i] for i in joint]
    r = {
        "families": len(before),
        "joint_success": len(joint),
        "baseline_status": dict(Counter(x["status"] for x in before)),
        "candidate_status": dict(Counter(x["status"] for x in after)),
        "status_pairs": dict(
            Counter(f"{x['status']} -> {y['status']}" for x, y in zip(before, after))
        ),
        "median_ratio": {
            k: median(y[k] / x[k] for x, y in zip(before, after) if x[k] > 0)
            for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
        },
        "all_attempts_median": {
            name: {
                k: median(x[k] for x in arm)
                for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
            }
            for name, arm in (("baseline", before), ("candidate", after))
        },
        "root_correct_and_completed": [
            sum(x.get("root_correct", False) for x in arm) for arm in (before, after)
        ],
    }
    if joint:
        keys = ("objective", "log_sequence", "RF", "RF_unrooted", "root_correct")
        r["delta"] = {
            k: delta_report(
                [float(y[k]) - float(x[k]) for x, y in zip(base_good, candidate_good)]
            )
            for k in keys
        }
        r["joint_evaluations_median"] = {
            n: median(x["evaluations"] for x in arm)
            for n, arm in (("baseline", base_good), ("candidate", candidate_good))
        }
        r["joint_cpu_median_ratio"] = median(
            y["cpu_seconds"] / x["cpu_seconds"]
            for x, y in zip(base_good, candidate_good)
        )
        r["objective_within_0.01"] = sum(
            y["objective"] - x["objective"] >= -0.01
            for x, y in zip(base_good, candidate_good)
        ) / len(joint)
        r["negative_family_fp"] = [
            sum(arm[i]["T"][1] > 0 for i in joint if old[selected[i]]["transfer"] == 0)
            for arm in (before, after)
        ]
        r["negative_joint_families"] = sum(
            old[selected[i]]["transfer"] == 0 for i in joint
        )
        for key, kind in (("T", "F1"), ("D", "recall"), ("X", "recall")):
            r[key] = event_report(base_good, candidate_good, key, kind)
    scored = [i for i, item in enumerate(after) if item["status"] == "success"]
    recovered = [i for i in scored if before[i]["status"] != "success"]
    r["newly_completed"] = len(recovered)
    if recovered:
        r["newly_completed_root_correct"] = sum(
            after[i]["root_correct"] for i in recovered
        )
        r["newly_completed_T_D_X"] = {
            event: np.asarray([after[i][event] for i in recovered]).sum(axis=0).tolist()
            for event in ("T", "D", "X")
        }
    return r


report = {
    g: {
        m: summarize([f for f in new if g == "all" or new[f]["generator"] == g], m)
        for m in arms
    }
    for g in ("all", "gamma", "free", "free_invariant")
    if any(g == "all" or new[f]["generator"] == g for f in new)
}
a.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
