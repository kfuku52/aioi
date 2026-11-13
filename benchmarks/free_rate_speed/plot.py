"""Plot paired FreeRate search costs and completion."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("baseline", type=Path)
p.add_argument("candidate", type=Path)
p.add_argument("output", type=Path)
a = p.parse_args()
before = {r["family"]: r for r in map(json.loads, a.baseline.read_text().splitlines())}
after = {r["family"]: r for r in map(json.loads, a.candidate.read_text().splitlines())}
for family in ("gamma-000", "free-002", "free_invariant-004", "free_invariant-005"):
    after.pop(family, None)
labels = ("+R4 before", "+R4 after", "+R4+I before", "+R4+I after")
colors = ("#64748b", "#107a70", "#64748b", "#107a70")
fig, axes = plt.subplots(1, 3, figsize=(11.3, 3.6), layout="constrained")
fig.suptitle(
    f"FreeRate ordinary DTLX search · {len(after)} families", fontsize=15, weight="bold"
)
paired = [(arm, m) for m in ("R4", "R4+I") for arm in (before, after)]
for ax, metric, name in zip(
    axes[:2],
    ("wall_seconds", "cpu_seconds"),
    ("Wall time (s)", "CPU time (s)"),
    strict=True,
):
    whiskers = []
    for i, ((arm, m), color) in enumerate(zip(paired, colors, strict=True)):
        values = [arm[f]["search"][m][metric] for f in after]
        b = boxplot_stats(values, whis=1.5)[0]
        whiskers.extend((b["whislo"], b["whishi"]))
        plot = ax.bxp(
            [b],
            positions=[i],
            orientation="horizontal",
            widths=0.55,
            showfliers=False,
            patch_artist=True,
            manage_ticks=False,
        )
        plot["boxes"][0].set(facecolor=color, edgecolor=color, alpha=0.35)
        plot["medians"][0].set(color=color, linewidth=1.5)
    pad = (max(whiskers) - min(whiskers)) * 0.06
    ax.set_xlim(max(0, min(whiskers) - pad), max(whiskers) + pad)
    ax.set_xlabel(name + "  ← lower is better")
for i, ((arm, m), color) in enumerate(zip(paired, colors, strict=True)):
    n = sum(arm[f]["search"][m]["status"] == "success" for f in after)
    rate = 100 * n / len(after)
    axes[2].barh(i, rate, height=0.55, color=color, alpha=0.52)
    axes[2].text(min(rate + 2, 100), i, f"{n}/{len(after)}", va="center", fontsize=9)
axes[2].set_xlim(0, 116)
axes[2].set_xticks((0, 25, 50, 75, 100))
axes[2].set_xlabel("Completed within limits (%)\nhigher is better →")
for i, ax in enumerate(axes):
    ax.set_ylim(3.55, -0.55)
    ax.set_yticks(range(4), labels if i == 0 else [])
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.18)
fig.supxlabel(
    "All attempts enter the timing statistics. Boxes use 1.5 IQR whiskers. Wall times are descriptive.",
    fontsize=9,
)
for ext in (".png", ".pdf"):
    fig.savefig(a.output.with_suffix(ext), dpi=180, facecolor="white")
