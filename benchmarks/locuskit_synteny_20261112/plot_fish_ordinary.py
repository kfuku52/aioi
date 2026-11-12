"""Plot fish atlas agreement, discarded synteny support and wall time."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np


METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
COLORS = ("#5d6475", "#5d6475", "#26678c", "#26678c", "#26678c", "#14796d")


def render(document, output):
    results = document["results"]
    by_method = {m: {family["family"]: row for family in results for row in family["rows"]
                     if row["method"] == m and row["status"] == "success"} for m in METHODS}
    common = sorted(set.intersection(*(set(rows) for rows in by_method.values())))
    if not common:
        raise ValueError("There are no families with six successful estimates")
    random = np.random.default_rng(20261113)
    bootstrap = random.integers(0, len(common), (10000, len(common)))
    fig, (score, support, wall) = plt.subplots(1, 3, figsize=(11, 3.7), layout="constrained",
                                               gridspec_kw={"width_ratios": [1.12, 1, 1.18]})
    fig.suptitle(f"Ordinary search on {len(results)} teleost gene families", weight="bold", fontsize=15)
    wall_stats = []
    lower_limits = []
    for position, (method, color) in enumerate(zip(METHODS, COLORS, strict=True)):
        rows = [by_method[method][name] for name in common]
        counts = np.asarray([(row["tp"], row["fp"], row["different_pairs"]) for row in rows])

        def f1(array):
            tp, fp, positive = np.moveaxis(array, -1, 0)
            return 200 * tp / (tp + fp + positive)

        estimate = f1(counts.sum(axis=0))
        lower, upper = np.percentile(f1(counts[bootstrap].sum(axis=1)), [2.5, 97.5])
        score.errorbar(estimate, position, xerr=[[max(0, estimate - lower)], [max(0, upper - estimate)]],
                       color=color, marker="o", markersize=4, capsize=3)
        lower_limits.append(lower)
        failures = len(results) - len(by_method[method])
        item = document["summary"][method]
        lost = item["lost_families"]
        support.barh(position, lost, color=color, height=.42, alpha=.58)
        support.text(lost + .15, position, f"{lost}/{item['evidence_families']}", va="center", fontsize=8)
        measurements = [row["wall_seconds"] for row in by_method[method].values()]
        stats = boxplot_stats(measurements, whis=1.5)[0]
        artists = wall.bxp([stats], positions=[position], widths=.46, showfliers=False,
                           orientation="horizontal", patch_artist=True, manage_ticks=False)
        artists["boxes"][0].set(facecolor=color, alpha=.24, edgecolor=color)
        artists["medians"][0].set(color=color, linewidth=1.5)
        wall_stats.append(stats)
        if failures:
            score.annotate(f"{failures} incomplete", (lower, position), xytext=(-5, 0),
                           textcoords="offset points", ha="right", va="center", fontsize=7)

    score.set_title(f"Atlas copy agreement · {len(common)} common families", fontsize=10)
    support.set_title("Initial synteny support lost", fontsize=10)
    wall.set_title("Ordinary-search runtime", fontsize=10)
    score.set_xlabel("WGD-copy F1 (%)  → higher is better")
    support.set_xlabel("Families  ← lower is better")
    wall.set_xlabel("Wall time (s)  ← lower is better")
    score.set_xlim(max(0, min(lower_limits) - 7), 100.7)
    support.set_xlim(0, max(3, max(x["lost_families"] for x in document["summary"].values()) + 2.1))
    wall.set_xlim(0, max(s["whishi"] for s in wall_stats) * 1.05)
    for axis in (score, support, wall):
        axis.set_yticks(range(len(METHODS)), [m.replace("_", " ") for m in METHODS] if axis is score else [])
        axis.set_ylim(len(METHODS) - .5, -.5)
        axis.grid(axis="x", alpha=.18)
        axis.spines[["top", "right"]].set_visible(False)
        axis.tick_params(labelsize=8)
    for suffix in (".png", ".pdf"):
        fig.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    read = gzip.open if args.summary.suffix == ".gz" else open
    with read(args.summary, "rt") as stream:
        render(json.load(stream), args.output)


if __name__ == "__main__":
    main()
