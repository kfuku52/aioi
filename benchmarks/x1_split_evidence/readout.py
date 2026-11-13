"""Aggregate paired X1 decoder results and plot the independent differences."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

ARMS = ("fitted", "generating")
METHODS = ("native", "candidate")


def metrics(rows, arm, method):
    values = [r["arms"][arm][method]["metrics"] for r in rows]
    counts = {k: [sum(x[k][i] for x in values) for i in range(3)]
              for k in ("T", "T_recipient_signature", "D_counts", "X_counts")}
    tp, fp, fn = counts["T"]
    d, _, dn = counts["D_counts"]
    x, _, xn = counts["X_counts"]
    negatives = [v for r, v in zip(rows, values, strict=True) if r["case"]["transfer"] == 0]
    return {"counts": counts, "T_f1": 2*tp/(2*tp+fp+fn), "D_recall": d/(d+dn),
            "X_recall": x/(x+xn), "T_FPR_counts": [sum(v["T"][1] > 0 for v in negatives), len(negatives)]}


def paired(rows, arm):
    if not rows:
        return {}
    draws = np.random.default_rng(968131300).integers(0, len(rows), size=(5000, len(rows)))
    intervals = {}
    for label, key in (("T_f1", "T"), ("D_recall", "D_counts"), ("X_recall", "X_counts")):
        values = []
        for method in METHODS:
            table = np.array([r["arms"][arm][method]["metrics"][key] for r in rows])
            tp, fp, fn = table[draws].sum(axis=1).T
            numerator, denominator = (2*tp, 2*tp+fp+fn) if key == "T" else (tp, tp+fn)
            values.append(np.divide(numerator, denominator, out=np.full(len(tp), np.nan), where=denominator > 0))
        intervals[label] = np.nanquantile(values[1] - values[0], [.025, .975]).tolist()
    return intervals


def group(rows):
    summary = {"families": len(rows), "family_status": dict(Counter(r["status"] for r in rows)), "arms": {}}
    for arm in ARMS:
        def status(row, method):
            return row.get("arms", {}).get(arm, {}).get(method, {}).get("status", row["status"])
        matches = [r for r in rows if all(status(r, method) == "success" for method in METHODS)]
        result = {m: {"status": dict(Counter(status(r, m) for r in rows))}
                  | (metrics(matches, arm, m) if matches else {}) for m in METHODS}
        if matches:
            result["paired_delta_95"] = paired(matches, arm)
            result["event_signature_disagreements_with_equal_python_control_score"] = dict(Counter(
                k for r in matches for k in r["arms"][arm]["python_baseline_changed_events"]))
            result["tied_control_count"] = sum(bool(r["arms"][arm]["python_baseline_changed_events"]) for r in matches)
            result["changed_families"] = sum(any(
                Counter(r["arms"][arm]["native"]["events"][k]) != Counter(r["arms"][arm]["candidate"]["events"][k])
                for k in ("T2", "D", "X")) for r in matches)
            result["same_fitted_parameters"] = len(matches)
            result["python_baseline_T2_counts"] = [sum(r["arms"][arm]["python_baseline_metrics"]["T"][i]
                                                     for r in matches) for i in range(3)]
            result["true_T2_event_changes"] = dict(Counter({
                "recovered": sum(true_changes(r, arm)[0] for r in matches),
                "lost": sum(true_changes(r, arm)[1] for r in matches),
            }))
            result["eta_zero_exact_control_matches"] = sum(r["arms"][arm]["native"]["model"]["eta"] == 0 for r in matches)
            result["native_max_evaluations"] = max(r["arms"][arm]["native"]["evaluations"] for r in matches)
            result["resources"] = {
                "native_medians": {k: float(np.median([r["timing"][arm][k] for r in matches]))
                                   for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")},
                "python_candidate_decoder_median_seconds": float(np.median(
                    [r["arms"][arm]["candidate"]["seconds"] for r in matches])),
            }
        summary["arms"][arm] = result
    return summary


def true_changes(row, arm):
    expected = Counter(tuple(tuple(part) for part in json.loads(item)) for item in row["case"]["truth"]["T2"])
    selected = row["arms"][arm]
    native, candidate = (
        expected & Counter(tuple(tuple(part) for part in json.loads(item))
                           for item in selected[method]["events"]["T2"]) for method in METHODS
    )
    return sum((candidate - native).values()), sum((native - candidate).values())


def screen(group):
    fit = group["arms"]["fitted"]
    a, b = (fit[m] for m in METHODS)
    complete = b["status"].get("success", 0) >= a["status"].get("success", 0)
    gain = b["T_f1"] - a["T_f1"]
    d = b["D_recall"] - a["D_recall"]
    x = b["X_recall"] - a["X_recall"]
    fp = b["T_FPR_counts"][0] - a["T_FPR_counts"][0]
    return {"pass": gain >= .02 and fp <= 0 and d >= -.02 and x >= -.05 and complete,
            "T_f1_delta": gain, "D_recall_delta": d, "X_recall_delta": x, "FP_delta": fp,
            "completion_preserved": complete}


def plot(groups, destination):
    fig, ax = plt.subplots(figsize=(9.5, 4.6), layout="constrained")
    labels = []
    for label, group, arm in groups:
        v = group["arms"][arm]
        for metric, name, color in (("T_f1", "Directional T2 F1", "#235f85"),
                                    ("D_recall", "Duplication recall", "#247860"),
                                    ("X_recall", "X recall", "#a65a26")):
            y = len(labels)
            lower, upper = v["paired_delta_95"][metric]
            delta = v["candidate"][metric] - v["native"][metric]
            ax.hlines(y, 100*lower, 100*upper, linewidth=2, color=color)
            ax.scatter(100*delta, y, color=color, s=25)
            labels.append(f"{label} · {name}")
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.axvline(0, linestyle="--", color="#555", linewidth=.8)
    ax.set_xlabel("Change with X1 evidence rule (percentage points) · higher is better")
    ax.set_title("Paired family differences with 95% intervals")
    ax.grid(axis="x", alpha=.18)
    for suffix in ("png", "pdf"):
        fig.savefig(destination / f"paired-accuracy.{suffix}", dpi=180)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("development", "confirmation", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir()
    result = {}
    for phase, n in (("development", 48), ("confirmation", 240)):
        folder = getattr(args, phase)
        registration = json.loads((folder / "registration.json").read_text())
        raw = (folder / "rows.jsonl").read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        assert [r["family"] for r in rows] == registration["families"]
        assert len({r["family"] for r in rows}) == n
        summary = group(rows)
        result[phase] = {"registration": registration, "overall": summary}
        if phase == "development":
            result[phase]["screen"] = screen(summary)
        else:
            complete = [r for r in rows if r["status"] == "success"]
            assert len({r["case"]["inputs"]["alignment.fasta"] for r in complete}) == len(complete)
            by_cohort = {name: group([r for r in complete if r["case"]["cohort"] == name])
                         for name in ("homogeneous", "profile")}
            high = group([r for r in complete if r["case"]["eta"] >= .7])
            result[phase].update(by_cohort=by_cohort, high_eta=high)
            plot([("Fitted", summary, "fitted"), ("Generating", summary, "generating"),
                  ("High η, generating", high, "generating")], args.output)
        (args.output / f"{phase}-rows.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (args.output / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
