"""Plot paired sensitivity of fish atlas agreement to physical-locus overlap."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from audit_fish_anchor_overlap import read_json


def render(data, output):
    figure, axis = plt.subplots(figsize=(8.2, 3.2), layout="constrained")
    axis.set_title("Teleost WGD copy agreement", loc="left", weight="bold", pad=40)
    axis.axvline(0, color="#53606b", linewidth=1)
    comparators = ("aioi_DTL", "aioi_DL", "GeneRax_DTL")
    for arm, offset, color, marker, label in (
        ("family_resampling", -.10, "#215f96", "o", f"Family resampling · {data['windows']['families']}"),
        ("window_block_resampling", .10, "#ad5319", "s", f"Shared-window components · {len(data['windows']['blocks'])}"),
    ):
        for position, method in enumerate(comparators):
            row = data["paired_delta"][arm][method]
            point = row["difference_pp"]
            low, high = row["percentile_ci_pp"]
            axis.errorbar(point, position + offset, xerr=[[point - low], [high - point]],
                          fmt=marker, markersize=4.5, color=color, capsize=3,
                          label=label if position == 0 else None)
    axis.set_yticks(range(len(comparators)), [method.replace("_", " ") for method in comparators])
    axis.set_ylim(len(comparators) - .5, -.5)
    axis.set_xlabel("aioi DTLX minus comparator F1 (percentage points)   → higher favors DTLX")
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=2, frameon=False, fontsize=9)
    axis.grid(axis="x", color="#dbe1e6", linewidth=.6)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="y", length=0)
    for suffix in (".png", ".pdf"):
        figure.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(read_json(args.audit), args.output)
