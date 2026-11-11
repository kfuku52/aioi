"""Summarize the six-method yeast duplication comparison."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binomtest

METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX", "Species_overlap")
MODES = ("full", "masked")
METRICS = {
    "exact": ("exact", None),
    "recall": ("tp", "different_pairs"),
    "fpr": ("fp", "same_pairs"),
}


def summarize(manifest, runs):
    by_key = {(r["family"], r["method"]): r for r in runs}
    if len(by_key) != len(runs):
        raise ValueError("Repeated run")
    result, paired = [], []
    for mode in MODES:
        cases = [c for c in manifest["families"] if c["mode"] == mode]
        per_method = {}
        for method in METHODS:
            observed = [by_key.pop((c["family"], method), {"status": "missing"}) for c in cases]
            complete = [r for r in observed if r["status"] == "success"]
            per_method[method] = {r["family"]: r for r in complete}
            rng = np.random.default_rng(20261111)
            for metric, (hits, denominator) in METRICS.items():
                hit = np.array([r[hits] for r in complete], dtype=int)
                total = np.array([r[denominator] if denominator else 1 for r in complete], dtype=int)
                interval = None
                if total.sum():
                    draws = rng.integers(len(complete), size=(10_000, len(complete)))
                    values = hit[draws].sum(axis=1) / total[draws].sum(axis=1)
                    interval = np.quantile(values, [.025, .975]).tolist()
                result.append({"mode": mode, "method": method, "metric": metric, "numerator": int(hit.sum()),
                               "denominator": int(total.sum()), "scheduled": len(cases), "complete": len(complete),
                               "statuses": dict(Counter(r["status"] for r in observed)), "ci95": interval})
        for control in ("aioi_DTL", "GeneRax_DTL"):
            left, right = per_method["aioi_DTLX"], per_method[control]
            common = sorted(left.keys() & right.keys())
            improvements = sum(left[k]["exact"] and not right[k]["exact"] for k in common)
            regressions = sum(right[k]["exact"] and not left[k]["exact"] for k in common)
            record = {"mode": mode, "control": control, "families": len(common),
                      "exact_improved": improvements, "exact_regressed": regressions,
                      "exact_p_unadjusted": binomtest(improvements, improvements + regressions, .5).pvalue
                      if improvements + regressions else 1.}
            if common:
                draws = np.random.default_rng(20261111).integers(len(common), size=(10_000, len(common)))
                for metric, (hits, denominator) in METRICS.items():
                    hit_diff = np.array([int(left[k][hits]) - int(right[k][hits]) for k in common])
                    total = np.array([left[k][denominator] if denominator else 1 for k in common])
                    if denominator and any(left[k][denominator] != right[k][denominator] for k in common):
                        raise ValueError("Pair denominators differ across methods")
                    if total.sum():
                        delta = hit_diff[draws].sum(axis=1) / total[draws].sum(axis=1)
                        record[metric] = {"difference": float(hit_diff.sum() / total.sum()),
                                          "ci95": np.quantile(delta, [.025, .975]).tolist()}
            paired.append(record)
    if by_key:
        raise ValueError("Unregistered run")
    return result, paired


def plot(summary, out):
    fig, axes = plt.subplots(2, 3, figsize=(14.2, 6.4))
    colors = ("#6e7880", "#29588b", "#6e7880", "#6e7880", "#35846b", "#b24c3e", "#92999e")
    titles = {"exact": "Both copies separated by one D  ↑",
              "recall": "Different-copy D recall  ↑", "fpr": "Same-copy false positive rate  ↓"}
    lookup = {(r["mode"], r["method"], r["metric"]): r for r in summary}
    for i, mode in enumerate(MODES):
        for j, metric in enumerate(METRICS):
            ax = axes[i, j]
            for k, (method, color) in enumerate(zip(METHODS, colors)):
                r = lookup[mode, method, metric]
                hits, total = r["numerator"], r["denominator"]
                if not total:
                    ax.text(.01, k, "unavailable", va="center")
                    continue
                rate = hits / total
                lo, hi = r["ci95"]
                ax.barh(k, rate, color=color, height=.62)
                ax.errorbar(rate, k, xerr=[[max(0, rate-lo)], [max(0, hi-rate)]], fmt="o",
                            color="#263239", markersize=2.5, capsize=2, linewidth=.85)
                ax.text(1.018, k, f"{hits}/{total}", va="center", fontsize=8)
            ax.set_xlim(-.015, 1.19)
            ax.set_ylim(len(METHODS)-.55, -.45)
            ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
            ax.set_yticks(range(len(METHODS)), [m.replace("_", " ") for m in METHODS] if not j else [])
            ax.set_axisbelow(True)
            ax.grid(axis="x", color="#e5e9ec", linewidth=.8)
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_title(titles[metric], loc="left", fontsize=10, pad=7)
    fig.suptitle("Yeast whole-genome duplication in ordinary gene-tree searches", x=.08, y=.97,
                 ha="left", fontsize=17, fontweight="bold")
    fig.text(.08, .884, "All phased copies", fontsize=12, weight="bold")
    fig.text(.08, .475, "One copy per species", fontsize=12, weight="bold")
    fig.text(.08, .022, "Intervals are descriptive 95% bootstrap intervals by family. Species overlap uses the shared starting tree.",
             fontsize=9)
    fig.subplots_adjust(left=.13, right=.985, top=.822, bottom=.11, wspace=.21, hspace=.63)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"yeast-duplication.{ext}", dpi=170, facecolor="white")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    runs = [json.loads(line) for line in a.results.read_text().splitlines()]
    summary, paired = summarize(json.loads(a.manifest.read_text()), runs)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps({"metrics": summary, "paired": paired}, indent=2) + "\n")
    fields = ("family", "mode", "method", "status", "exact", "tp", "different_pairs", "fp", "same_pairs",
              "wall_seconds", "cpu_seconds", "peak_rss_bytes", "total_evaluations", "validation_error")
    with (a.out / "family-results.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(runs)
    plot(summary, a.out)


if __name__ == "__main__":
    main()
