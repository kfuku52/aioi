"""Plot paired CPU ratios for the ordinary search and 1000-tip fixture."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("previous", type=Path)
p.add_argument("current", type=Path)
p.add_argument("large_rows", type=Path)
p.add_argument("output", type=Path)
a = p.parse_args()


def index(path):
    return {
        (r["dataset"], r["method"], r["repetition"]): r
        for r in json.loads(path.read_text())
        if r["method"].startswith("aioi")
    }


before, after = index(a.previous), index(a.current)
assert before.keys() == after.keys() and len(after) == 336
assert all(r["status"] == "success" for r in [*before.values(), *after.values()])
ordinary = [
    (
        name.replace("_", " "),
        [
            r["cpu_seconds"] / before[k]["cpu_seconds"]
            for k, r in after.items()
            if k[1] == name
        ],
    )
    for name in ("aioi_DL", "aioi_DTL", "aioi_DTLX")
]
large = [
    (r["case"], [q["after"]["cpu"] / q["before"]["cpu"] for q in r["pairs"][1:]])
    for r in map(json.loads, a.large_rows.read_text().splitlines())
]
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4), layout="constrained")
fig.suptitle("aioi · paired CPU time", fontsize=15, weight="bold")
for ax, series, title in zip(
    axes,
    (ordinary, large),
    ("Ordinary search · 112 inputs per method", "Fixed sequence work · 1,000 tips"),
    strict=True,
):
    stats = boxplot_stats([v for _, v in series], whis=1.5)
    artists = ax.bxp(
        stats,
        orientation="horizontal",
        showfliers=False,
        patch_artist=True,
        widths=0.54,
        manage_ticks=False,
    )
    for box, line in zip(artists["boxes"], artists["medians"], strict=True):
        box.set(facecolor="#0d8277", edgecolor="#107268", alpha=0.29)
        line.set(color="#0d7267", linewidth=1.5)
    lo = min(1, *(s["whislo"] for s in stats))
    hi = max(1, *(s["whishi"] for s in stats))
    pad = max(0.008, (hi - lo) * 0.065)
    ax.set_xlim(max(0, lo - pad), hi + pad)
    ax.set_ylim(len(series) + 0.55, 0.45)
    ax.set_yticks(range(1, len(series) + 1), [n for n, _ in series])
    ax.axvline(1, linestyle=":", color="#5e6770")
    ax.set_xlabel("CPU ratio after / before  ← lower is better")
    ax.set_title(title, fontsize=10, weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.19)
fig.supxlabel(
    "Boxes show 1.5 IQR whiskers. All pairs enter the statistics.", fontsize=9
)
for suffix in (".png", ".pdf"):
    fig.savefig(a.output.with_suffix(suffix), dpi=180, facecolor="white")
