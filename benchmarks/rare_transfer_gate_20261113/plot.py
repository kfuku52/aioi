"""Plot the locked rare-transfer comparison and its runtime distribution."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np

from run import PAIRS, read, select

ARMS = ("GeneRax_DTL", "aioi_DTL", "DTL_gate", "aioi_DTLX", "DTLX_gate")
LABELS = ("GeneRax DTL", "aioi DTL", "aioi DTL + gate", "aioi DTLX", "aioi DTLX + gate")
COLORS = ("#657386", "#28619f", "#28619f", "#14796d", "#14796d")


def save(fig, target):
    for ext in (".png", ".pdf"):
        fig.savefig(target.with_suffix(ext), dpi=180)
    plt.close(fig)


def bars(ax, groups, values, title, xlabel, xmax):
    offsets = np.linspace(-.31, .31, len(ARMS))
    for i, (label, color) in enumerate(zip(LABELS, COLORS)):
        bars = ax.barh(np.arange(len(groups)) + offsets[i], values[i], height=.135,
                       color="white" if i in (2, 4) else color, edgecolor=color,
                       hatch="///" if i in (2, 4) else None, label=label)
        for bar, value in zip(bars, values[i]):
            ax.text(value + .008*xmax, bar.get_y()+bar.get_height()/2, f"{value:.1%}",
                    fontsize=7, va="center")
    ax.set(yticks=range(len(groups)), yticklabels=groups, xlim=(0, xmax), title=title, xlabel=xlabel)
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=.15)
    ax.spines[["top", "right"]].set_visible(False)


def arms(group):
    comparisons = group["comparisons"]
    return {**group["ordinary"], **{m+"_gate": comparisons[m]["gated"] for m in PAIRS}}


def rate(group, metric):
    return [arms(group)[m][metric] for m in ARMS]


def real_rate(group, label):
    return [arms(group)[m]["labels"].get(label, 0) / arms(group)[m]["completed"] for m in ARMS]


def accuracy(simulation, plant, output):
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.6), layout="constrained")
    for ax, cohorts, labels, metric, title, axis, limit in (
        (axs[0, 0], ("DL", "DLX"), ("DL · 120", "DLX · 120"), "family_T2_call_rate",
         "Simulated families without transfer", "T2 false-positive rate  ← lower", .45),
        (axs[0, 1], ("DTL", "DTLX"), ("DTL · 120", "DTLX · 120"), "T2_recall",
         "Simulated rare-transfer cohorts", "Directional T2 recall  higher →", .65),
    ):
        values = np.asarray([rate(simulation[k], metric) for k in cohorts]).T
        bars(ax, labels, values, title, axis, max(limit, float(values.max())*1.22))
    for ax, suffix, label, denominators, title, axis, limit in (
        (axs[1, 0], "_vertical", "false_positive", (34, 100), "Plant vertical controls", "Any-transfer false-positive rate  ← lower", .32),
        (axs[1, 1], "_positive", "correct_direction", (3, 2), "Natural HGT blocks", "Correct direction  higher →", 1.16),
    ):
        groups = [f"{name} · {n}" for name, n in zip(("Alloteropsis", "Cuscuta"), denominators)]
        values = np.asarray([real_rate(plant[k+suffix], label) for k in ("grass", "dodder")]).T
        bars(ax, groups, values, title, axis, max(limit, float(values.max())*1.22))
    handles, labels = axs[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=5, frameon=False)
    save(fig, output / "accuracy")


def resources(rows, threshold, output):
    fig, axs = plt.subplots(1, 3, figsize=(11.6, 3.3), layout="constrained")
    metrics = (("wall_seconds", 1, "Wall time (s)"), ("cpu_seconds", 1, "CPU time (s)"),
               ("peak_rss_bytes", 2**20, "Peak RSS (MiB)"))
    groups = {m: [] for m in ARMS}
    for row in rows:
        for method in ARMS:
            if method.endswith("_gate"):
                result = select(row["components"], method.removesuffix("_gate"), threshold)
            else:
                result = row["ordinary"][method]
            if result["status"] == "success":
                groups[method].append(result)
    for i, (ax, (field, scale, label)) in enumerate(zip(axs, metrics)):
        ends = []
        for j, (method, color) in enumerate(zip(ARMS, COLORS)):
            stats = boxplot_stats([r[field]/scale for r in groups[method]], whis=1.5)[0]
            ends += [stats["whislo"], stats["whishi"]]
            artists = ax.bxp([stats], positions=[j], orientation="horizontal", showfliers=False,
                             patch_artist=True, widths=.55, manage_ticks=False)
            artists["boxes"][0].set(facecolor="white" if j in (2, 4) else color,
                                    edgecolor=color, hatch="///" if j in (2, 4) else None, alpha=.65)
            artists["medians"][0].set(color=color, linewidth=1.6)
        pad = .06 * (max(ends)-min(ends))
        ax.set(yticks=range(len(ARMS)), yticklabels=LABELS if i == 0 else [],
               xlim=(max(0, min(ends)-pad), max(ends)+pad), xlabel=label+"  ← lower")
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=.15)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"Ordinary search · {len(rows)} independent simulated families")
    save(fig, output / "resources")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    simulation = read(args.run / "confirmation/summary.json")
    plant = read(args.run / "plant/summary.json")
    rows = [json.loads(line) for line in (args.run / "confirmation/rows.jsonl").read_text().splitlines()]
    args.output.mkdir(parents=True, exist_ok=True)
    accuracy(simulation["results"], plant["results"], args.output)
    resources(rows, simulation["lock"]["threshold_nats"], args.output)


if __name__ == "__main__":
    main()
