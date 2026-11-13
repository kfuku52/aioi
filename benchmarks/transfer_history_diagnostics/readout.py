"""Summarize paired fixed-root event errors and draw the history comparison."""

import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

ARMS = ("fitted", "true_eta", "true_transfer", "generating")
OUTCOMES = ("absent", "S", "D", "wrong_branches", "reversed", "correct")


def ratio(a, b):
    return a / b if b else None


def f1(v):
    tp, fp, fn = v
    return ratio(2 * tp, 2 * tp + fp + fn)


def winner(values, exclude=()):
    selected = {k: v for k, v in values.items() if k not in exclude}
    highest = max(selected.values())
    tied = [k for k, v in selected.items() if math.isclose(v, highest, rel_tol=2e-9, abs_tol=1e-14)]
    return tied[0] if len(tied) == 1 else "tie"


def successes(rows, arm):
    return [r for r in rows if r.get("arms", {}).get(arm, {}).get("status") == "success"]


def counts(rows, arm):
    result = [0, 0, 0]
    for row in successes(rows, arm):
        for i, value in enumerate(row["arms"][arm]["metrics"]["T"]):
            result[i] += value
    return result


def contrast(rows, arm):
    pairs = successes(successes(rows, "fitted"), arm)
    if not pairs:
        return {}
    x, y = (np.array([r["arms"][a]["metrics"]["T"] for r in pairs]) for a in ("fitted", arm))
    idx = np.random.default_rng(936131301).integers(0, len(pairs), size=(4000, len(pairs)))
    def bootstrap(v):
        tp, fp, fn = v[idx].sum(axis=1).T
        return np.divide(2*tp, 2*tp+fp+fn, out=np.full(len(idx), np.nan), where=(2*tp+fp+fn) > 0)
    interval = np.nanquantile(bootstrap(y)-bootstrap(x), [.025, .975]).tolist()
    return {"pairs": len(pairs), "fitted": counts(pairs, "fitted"), "alternative": counts(pairs, arm),
            "delta_f1_95": interval}


def arm_summary(rows, arm):
    good = successes(rows, arm)
    fits = [r["arms"][arm] for r in good]
    negative = [r for r in rows if r.get("transfer") == 0]
    called_negative = [r for r in successes(negative, arm) if r["arms"][arm]["metrics"]["T"][1] > 0]
    t = counts(rows, arm)
    d = [sum(x["metrics"]["D_counts"][i] for x in fits) for i in range(3)]
    x = [sum(v["metrics"]["X_counts"][i] for v in fits) for i in range(3)]
    targets = [v for result in fits for v in result["target_events"]]
    misses = [v for v in targets if v["true"] and not v["called"]]
    timing = [r["timing"]["refit" if arm == "fitted" else arm] for r in good]
    return {
        "statuses": dict(Counter(r.get("arms", {}).get(arm, {}).get("status", r["status"]) for r in rows)),
        "T2_counts": t, "T2_f1": f1(t), "T2_recall_all": ratio(t[0], sum(r.get("true_T2", 0) for r in rows)),
        "negative_family_FP": [len(called_negative), len(successes(negative, arm)), len(negative)],
        "D_counts": d, "D_recall": ratio(d[0], d[0] + d[2]),
        "X_counts": x, "X_recall": ratio(x[0], x[0] + x[2]),
        "T_zero": sum(f["model"]["dtl_parameters"]["transfer"] == 0 for f in fits),
        "eta_one": sum(f["model"]["eta"] == 1 for f in fits),
        "zero_mass": sum(v["mass"]["correct"] == 0 for v in misses),
        "strict_best_T2_mass_among_misses": sum(v["strict_best_T2"] for v in misses),
        "missed_largest_mass": dict(Counter(winner(v["mass"]) for v in misses)),
        "missed_best_other_derivation": dict(Counter(winner(v["relative_max_weight"], ("correct",)) for v in misses)),
        "missed_positive_weight_log_gap": [float(np.quantile([-math.log(v["relative_max_weight"]["correct"])
            for v in misses if v["relative_max_weight"]["correct"] > 0], q)) for q in (.25, .5, .75)]
            if any(v["relative_max_weight"]["correct"] > 0 for v in misses) else [],
        "checks_against_native": len(targets), "indicator_audits": sum(v.get("independent_indicator_audit", False) for v in targets),
        "resource_medians": {k: float(np.median([t[k] for t in timing])) for k in
                             ("wall_seconds", "cpu_seconds", "peak_rss_bytes")} if timing else {},
        "paired_with_fitted": contrast(rows, arm) if arm != "fitted" else {},
    }


def group(rows):
    output = {"families": len(rows), "arms": {arm: arm_summary(rows, arm) for arm in ARMS}}
    missed = [(r, v) for r in successes(rows, "fitted") for v in r["arms"]["fitted"]["target_events"]
              if v["true"] and not v["called"]]
    zero = [(r, v) for r, v in missed if v["mass"]["correct"] == 0]
    output["fitted_zero_partition"] = dict(Counter(
        "T=0" if r["arms"]["fitted"]["model"]["dtl_parameters"]["transfer"] == 0
        else "eta=1" if r["arms"]["fitted"]["model"]["eta"] == 1
        else "eta_below_one_positive_T" for r, _ in zero
    ))
    output["fitted_negligible_positive_mass"] = sum(0 < v["mass"]["correct"] < 1e-12 for _, v in missed)
    output["fitted_zero_with_eta_one_and_split_in_G"] = sum(
        r["arms"]["fitted"]["model"]["dtl_parameters"]["transfer"] > 0
        and r["arms"]["fitted"]["model"]["eta"] == 1 and v["in_G"] for r, v in zero
    )
    output["followup_of_fitted_misses"] = {}
    for arm in ARMS[1:]:
        changes = Counter()
        for row, target in missed:
            follow = next((v for v in row["arms"][arm].get("target_events", [])
                           if v["event"] == target["event"]), None)
            if follow is None:
                changes["unavailable"] += 1
                continue
            changes["recovered"] += int(follow["called"])
            if target["mass"]["correct"] == 0:
                changes["restored_positive_mass"] += int(follow["mass"]["correct"] > 0)
                changes["zero_mass_recovered"] += int(follow["called"])
        output["followup_of_fitted_misses"][arm] = dict(changes)
    return output


def plot(summary, dest):
    labels = ("Split absent", "Speciation", "Duplication", "Other branches", "Reverse orientation", "Correct", "Tied")
    keys = (*OUTCOMES, "tie")
    items = (("Largest summed posterior mass", "missed_largest_mass"),
             ("Highest-weight competing derivation", "missed_best_other_derivation"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, layout="constrained")
    y = np.arange(len(labels))
    for ax, (title, key) in zip(axes, items, strict=True):
        for offset, arm, legend, color in ((-.18, "fitted", "Fitted parameters", "#336d98"),
                                            (.18, "generating", "Generating parameters", "#b77431")):
            counts = summary[arm][key]
            ax.barh(y + offset, [counts.get(k, 0) for k in keys], height=.33, label=legend, color=color)
        ax.set_yticks(y, labels)
        ax.set_title(title)
        ax.set_xlabel("Missed true directional T2 events (count)")
        ax.grid(axis="x", alpha=.16)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].invert_yaxis()
    axes[1].legend(loc="lower right")
    for suffix in ("png", "pdf"):
        fig.savefig(dest / f"competing-histories.{suffix}", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--confirmation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    output = {}
    for phase in ("development", "confirmation"):
        directory = getattr(args, phase)
        registration = json.loads((directory / "registration.json").read_text())
        raw = (directory / "rows.jsonl").read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        assert [r["family"] for r in rows] == registration["families"]
        assert len(set(registration["families"])) == (48 if phase == "development" else 240)
        output[phase] = {"registration": registration, "overall": group(rows)}
        if phase == "confirmation":
            output[phase]["by_generator"] = {g: group([r for r in rows if r.get("generator") == g])
                                             for g in ("homogeneous", "profile")}
        (args.output / f"{phase}-rows.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    plot(output["confirmation"]["overall"]["arms"], args.output)
    (args.output / "summary.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
