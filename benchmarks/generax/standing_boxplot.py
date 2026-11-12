"""Draw family-level RF, runtime and RSS from a complete standing result."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

METHODS = (
    ("GeneRax_DL", "GeneRax DL", "#657386"),
    ("GeneRax_DTL", "GeneRax DTL", "#657386"),
    ("aioi_DL", "aioi DL", "#28619F"),
    ("aioi_DTL", "aioi DTL", "#28619F"),
    ("aioi_DTLX", "aioi DTLX", "#14796D"),
)
METRICS = (
    ("Normalized unrooted RF", lambda row: row["metrics"]["unrooted_rf_normalized"]),
    ("Wall time (s)", lambda row: row["wall_seconds"]),
    ("Peak RSS (MiB)", lambda row: row["process_peak_rss_bytes"] / 2**20),
)


def draw(rows, output):
    groups = defaultdict(lambda: defaultdict(list))
    slots = set()
    for row in rows:
        slot = row["dataset"], row["repetition"], row["method"]
        if row["status"] != "success" or slot in slots:
            raise ValueError("This figure requires a complete and unique standing inventory")
        slots.add(slot)
        groups[row["method"]][row["family"]].append(row)
    keys = {method for method, _, _ in METHODS}
    if set(groups) != keys or any(
        (dataset, rep, method) not in slots
        for dataset, rep, _ in slots for method in keys
    ):
        raise ValueError("The standing inputs differ among methods")
    families = {family for group in groups.values() for family in group}
    if any(set(group) != families for group in groups.values()):
        raise ValueError("The family inventories differ among methods")
    cases = len({dataset for dataset, _, _ in slots})
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.6), layout="constrained")
    fig.suptitle(f"Standing five-method comparison · {len(families)} families, {cases} inputs",
                 fontsize=14, weight="bold")
    for index, (ax, (label, measure)) in enumerate(zip(axes, METRICS, strict=True)):
        bounds = []
        for row, (method, _, color) in enumerate(METHODS):
            data = [mean(measure(value) for value in observations)
                    for observations in groups[method].values()]
            stats = boxplot_stats(data, whis=1.5)[0]
            bounds.append((stats["whislo"], stats["whishi"]))
            artists = ax.bxp([stats], positions=[row], orientation="horizontal", widths=.54,
                             showfliers=False, patch_artist=True, manage_ticks=False)
            artists["boxes"][0].set(facecolor=color, edgecolor=color, alpha=.32)
            artists["medians"][0].set(color=color, linewidth=1.5)
        lower, upper = min(pair[0] for pair in bounds), max(pair[1] for pair in bounds)
        pad = (upper-lower)*.06
        ax.set_xlim(max(0, lower-pad), upper+pad)
        ax.set_ylim(len(METHODS)-.5, -.5)
        ax.set_yticks(range(len(METHODS)), [name if index == 0 else "" for _, name, _ in METHODS])
        ax.set_xlabel(f"{label}  ← lower")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=.18)
    output.parent.mkdir(parents=True, exist_ok=True)
    for suffix in (".png", ".pdf"):
        fig.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(json.loads(gzip.decompress(args.archive.read_bytes())), args.output)


if __name__ == "__main__":
    main()
