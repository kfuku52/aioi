"""Plot directional transfer and rooted-tree accuracy by simulated process."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

METHODS = (
    ("GeneRax_DL", "GeneRax DL", "#45546B"),
    ("GeneRax_DTL", "GeneRax DTL", "#45546B"),
    ("aioi_DL", "aioi DL", "#285F9E"),
    ("aioi_DLX", "aioi DLX", "#285F9E"),
    ("aioi_DTL", "aioi DTL", "#285F9E"),
    ("aioi_DTLX", "aioi DTLX", "#14796D"),
)


def interval(value, draws):
    samples = value[draws].mean(axis=1)
    return float(value.mean()), np.quantile(samples, [.025, .975])


def metrics(group, method, draws, has_transfer):
    events = np.asarray([row[method]["T"] for row in group])
    if has_transfer:
        def f1(tp, fp, fn):
            return 2 * tp / (2 * tp + fp + fn)
        point = f1(*events.sum(axis=0))
        limits = np.quantile(f1(*events[draws].sum(axis=1).T), [.025, .975])
        transfer = point, limits
    else:
        transfer = interval(events[:, 1] > 0, draws)
    rf = interval(np.asarray([row[method]["RF"] for row in group]), draws)
    return transfer, rf


def render(rows, output):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.6), layout="constrained")
    fig.suptitle("Transfer and tree accuracy on known histories", fontsize=15, weight="bold")
    for col, cohort in enumerate(("DL", "DTL", "DTLX")):
        group = [row for row in rows if row["cohort"] == cohort
                 and all(row[method]["status"] == "success" for method, _, _ in METHODS)]
        if not group:
            raise ValueError(f"No complete six-method families in {cohort}")
        draws = np.random.default_rng(121126411).integers(len(group), size=(10000, len(group)))
        has_transfer = cohort != "DL"
        panels = axes[:, col]
        panels[0].set_title(f"{cohort} generator · {len(group)} families")
        max_values = [0.0, 0.0]
        for i, (method, _, color) in enumerate(METHODS):
            for j, (point, (lo, hi)) in enumerate(metrics(group, method, draws, has_transfer)):
                scale = 100 if j == 0 else 1
                value, lo, hi = point * scale, lo * scale, hi * scale
                panels[j].errorbar(
                    value, i, xerr=[[max(0.0, value-lo)], [max(0.0, hi-value)]],
                    color=color, marker="o", markersize=4, capsize=3,
                )
                max_values[j] = max(max_values[j], hi, value)
        for j, ax in enumerate(panels):
            ax.set_xlim(0, max_values[j] * 1.06 or 1)
            ax.set_yticks(range(len(METHODS)), [label if col == 0 else "" for _, label, _ in METHODS])
            ax.set_ylim(len(METHODS) - .5, -.5)
            ax.grid(axis="x", alpha=.18)
            ax.spines[["right", "top"]].set_visible(False)
            ax.tick_params(axis="both", labelsize=8)
        panels[0].set_xlabel("T2 F1 (%)  higher →" if has_transfer else "T2 family FPR (%)  ← lower")
        panels[1].set_xlabel("Normalized rooted RF  ← lower")
    # Common F1 axes facilitate comparison between both transfer generators.
    upper_f1 = max(axes[0, col].get_xlim()[1] for col in (1, 2))
    for col in (1, 2):
        axes[0, col].set_xlim(0, upper_f1)
    upper_rf = max(ax.get_xlim()[1] for ax in axes[1])
    for ax in axes[1]:
        ax.set_xlim(0, upper_rf)
    output.parent.mkdir(parents=True, exist_ok=True)
    for suffix in (".png", ".pdf"):
        fig.savefig(output.with_suffix(suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render([json.loads(line) for line in args.rows.read_text().splitlines()], args.output)


if __name__ == "__main__":
    main()
