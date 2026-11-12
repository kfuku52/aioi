"""Plot held-out family false-positive rates and successful wall times."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

METHODS = (
    ("GeneRax_DL", "GeneRax DL", "#45546B"),
    ("GeneRax_DTL", "GeneRax DTL", "#45546B"),
    ("aioi_DL", "aioi DL", "#285F9E"),
    ("aioi_DLX", "aioi DLX", "#285F9E"),
    ("aioi_DTL", "aioi DTL", "#285F9E"),
    ("aioi_DTLX", "aioi DTLX", "#14796D"),
)


def render(root, summary, output):
    cohorts = {"grass": "Alloteropsis panel", "dodder": "Cuscuta panel"}
    fig, axes = plt.subplots(2, 2, figsize=(9.4, 6.7), layout="constrained")
    fig.suptitle("Held-out plant vertical-inheritance controls", fontsize=15, weight="bold")
    for i, panel in enumerate(summary):
        cohort = panel["cohort"]
        rate, wall = axes[i]
        rate.set_title(f"{cohorts[cohort]} · {panel['families']} families")
        wall.set_title("Normal-search wall time")
        rows = [json.loads(line) for line in (root / f"{cohort}-results" / "results.jsonl").read_text().splitlines()]
        wall_stats = []
        for j, (method, _, color) in enumerate(METHODS):
            item = panel["methods"][method]
            if item["completed_fpr"] is not None:
                estimate = 100 * item["completed_fpr"]
                lower, upper = [100 * x for x in item["completed_fpr_exact_95_percent_interval"]]
                rate.errorbar(
                    estimate, j, xerr=[[max(0, estimate - lower)], [max(0, upper - estimate)]],
                    color=color, marker="o", markersize=4, capsize=3,
                )
                rate.annotate(
                    f"{item['false_positives']}/{item['completed']}", (upper, j),
                    xytext=(5, 0), textcoords="offset points", va="center", color=color, fontsize=8,
                )
            values = [row["wall_seconds"] for row in rows if row["method"] == method and row["status"] == "success"]
            if values:
                stats = boxplot_stats(values, whis=1.5)[0]
                artists = wall.bxp([stats], positions=[j], showfliers=False, orientation="horizontal",
                                   patch_artist=True, manage_ticks=False, widths=.54)
                artists["boxes"][0].set(facecolor=color, alpha=.23, edgecolor=color)
                artists["medians"][0].set(color=color, linewidth=1.5)
                wall_stats.append(stats)
        upper_rate = max((
            item["completed_fpr_exact_95_percent_interval"][1]
            for item in panel["methods"].values() if item["completed_fpr"] is not None
        ), default=0.0)
        rate.set_xlim(0, max(4, upper_rate * 120))
        if wall_stats:
            wall.set_xlim(0, max(s["whishi"] for s in wall_stats) * 1.04)
        rate.set_xlabel("Families with a transfer (%)  ← lower is better")
        wall.set_xlabel("Wall time (s)  ← lower is better")
        for ax in (rate, wall):
            ax.set_yticks(range(len(METHODS)), [label for _, label, _ in METHODS])
            ax.set_ylim(len(METHODS) - .5, -.5)
            ax.grid(axis="x", alpha=.18)
            ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(axis="both", labelsize=8)
    output.parent.mkdir(parents=True, exist_ok=True)
    for suffix in (".png", ".pdf"):
        fig.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.root, json.loads(args.summary.read_text()), args.output)


if __name__ == "__main__":
    main()
