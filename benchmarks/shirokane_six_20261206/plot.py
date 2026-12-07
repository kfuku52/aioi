"""Render the SHIROKANE CPU benchmark from the verified per-run TSV."""

import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullLocator

REPORT = Path(__file__).resolve().parent / "report"
SOURCE = REPORT / "all-runs.tsv"
EVENTS = REPORT / "all-runs-events.tsv"
METHODS = (
    ("GeneRax_DL", "GeneRax DL", 0),
    ("aioi_DL", "aioi DL", 1),
    ("aioi_DLX", "aioi DLX", 2),
    ("GeneRax_DTL", "GeneRax DTL", 3.3),
    ("aioi_DTL", "aioi DTL", 4.3),
    ("aioi_DTLX", "aioi DTLX", 5.3),
)
REGIMES = {"DTL": "dtl-", "DTL + ILS": "dtl-ils-"}
INK = "#172836"
MUTED = "#425769"
GRID = "#dce5eb"
BLUE = "#3a5e8c"
TEAL = "#00786a"


def load_runs():
    with SOURCE.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if len(rows) != 72 or len({(row["panel"], row["method"]) for row in rows}) != 72:
        raise ValueError("Expected one result per method for each of the 12 inputs.")
    plans = json.loads((REPORT.parent / "suite.json").read_text())
    panels = {item["id"]: item for item in plans["panels"]}
    expected = json.loads((REPORT / "summary.json").read_text())
    with EVENTS.open(newline="") as stream:
        events = list(csv.DictReader(stream, delimiter="\t"))
    counts = {(e["panel"], e["method"]): e for e in events}
    if len(events) != 72 or set(counts) != {(r["panel"], r["method"]) for r in rows}:
        raise ValueError("Event inventory differs from the verified endpoint inventory.")
    for row in rows:
        panel = panels[row["panel"]]
        row["wall_minutes"] = float(row["wall_s"]) / 60
        row["peak_rss_mib"] = float(row["sampled_tree_peak_rss_mib"])
        count = counts[(row["panel"], row["method"])]
        if count["inference_status"] != row["status"]:
            raise ValueError(f"Event reconstruction status differs for {count}.")
        row["events"] = (
            sum(int(count[event]) for event in ("D", "T", "Lobs", "X"))
            if count["restoration_status"] == "success" else None
        )
        row["regime"] = panel["provenance"].get("regime")
        row["rf"] = None
        if row["mode"] == "synthetic":
            row["rf"] = float(row["nrf_truth"])
            computed_rf = int(row["rf_truth"]) / (2 * (int(row["tips"]) - 3))
            if not math.isclose(row["rf"], computed_rf):
                raise ValueError(
                    "Normalized RF differs from the verified split counts."
                )
    statuses = Counter(row["status"] for row in rows)
    if statuses != expected["statuses"]:
        raise ValueError("Outcome counts disagree with the archived benchmark readout.")
    by_method = {}
    for key, _, _ in METHODS:
        method = [row for row in rows if row["method"] == key]
        for regime, prefix in REGIMES.items():
            matching = [row for row in method if row["regime"] == prefix.rstrip("-")]
            if len(matching) != 4 or any(row["rf"] is None for row in matching):
                raise ValueError(f"Expected four points for {key} in {regime}.")
        counts = Counter(row["status"] for row in method)
        if len(method) != 12 or counts != expected["methods"][key]["status"]:
            raise ValueError(f"Unexpected coverage for {key}.")
        by_method[key] = method
    return by_method


def draw_samples(axis, rows, level, color, metric, marker_area=30):
    points = sorted(rows, key=lambda row: (row[metric], row["panel"]))
    positions = (0, -0.115, 0.115, -0.230, 0.230, -0.345, 0.345, -0.460, 0.460)
    placed = []
    runtime = metric == "wall_minutes"
    horizontal_gap = 0.085 if runtime else 0.008
    for row in points:
        x = math.log(row[metric]) if runtime else row[metric]
        used = {
            position
            for previous, position in placed
            if abs(x - previous) < horizontal_gap
        }
        offset = next((position for position in positions if position not in used), 0)
        placed.append((x, offset))
        normal = row["status"] == "normal"
        axis.scatter(
            row[metric],
            level + offset,
            marker="o" if normal else ">",
            facecolors=color if normal else "white",
            edgecolors=color,
            s=marker_area if normal else marker_area * 0.85,
            linewidths=0.85 if normal else 1.15,
            zorder=4,
        )


def make_figure(rows):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": GRID,
            "xtick.color": MUTED,
            "ytick.color": INK,
            "figure.facecolor": "white",
            "pdf.fonttype": 42,
        }
    )
    figure = plt.figure(figsize=(15.3, 6.05))
    body_y = 0.247
    body_h = 0.477
    runtime = figure.add_axes((0.116, body_y, 0.306, body_h))
    completion = figure.add_axes((0.435, body_y, 0.068, body_h), sharey=runtime)
    ram = figure.add_axes((0.510, body_y, 0.067, body_h), sharey=runtime)
    events = figure.add_axes((0.583, body_y, 0.090, body_h), sharey=runtime)
    text_axes = (completion, ram, events)
    accuracy = [
        figure.add_axes((left, body_y, 0.130, body_h), sharey=runtime)
        for left in (0.705, 0.856)
    ]

    for axis in (runtime, *text_axes, *accuracy):
        axis.set_ylim(5.85, -0.55)
        for spine in axis.spines.values():
            spine.set_visible(False)
        axis.tick_params(axis="y", length=0, pad=10)
        axis.tick_params(axis="x", length=0, pad=8)
        axis.axhline(2.65, linewidth=1, color=GRID, zorder=1)
        if axis not in text_axes:
            axis.set_axisbelow(True)
            axis.grid(axis="x", linewidth=0.65, color=GRID, alpha=0.9)
        if axis is not runtime:
            axis.tick_params(axis="y", labelleft=False)
    for axis in text_axes:
        axis.set_xlim(0, 1)
        axis.set_xticks([])

    for key, _, row in METHODS:
        values = rows[key]
        color = BLUE if key.startswith("GeneRax") else TEAL
        draw_samples(runtime, values, row, color, "wall_minutes")
        completed = [v["wall_minutes"] for v in values if v["status"] == "normal"]
        runtime.plot(
            [median(completed)] * 2,
            (row - 0.38, row + 0.38),
            color=INK,
            linewidth=1.4,
            zorder=3,
        )
        decoded = [v["events"] for v in values if v["events"] is not None]
        event_label = f"{sum(decoded):,}" if len(decoded) == len(values) else f"— ({len(decoded)}/12)"
        cells = (f"{len(completed)}/12", f"{max(v['peak_rss_mib'] for v in values):,.0f}", event_label)
        for axis, cell in zip(text_axes, cells, strict=True):
            axis.text(0.5, row, cell, ha="center", va="center", fontsize=10)
        for axis, prefix in zip(accuracy, REGIMES.values(), strict=True):
            selected = [
                value for value in values if value["regime"] == prefix.rstrip("-")
            ]
            draw_samples(axis, selected, row, color, "rf", marker_area=37)
            average = mean(value["rf"] for value in selected)
            axis.plot(
                [average] * 2,
                (row - 0.38, row + 0.38),
                color=INK,
                linewidth=1.4,
                zorder=3,
            )

    runtime.set_yticks(
        [row for _, _, row in METHODS], [label for _, label, _ in METHODS]
    )
    for label, (key, _, _) in zip(runtime.get_yticklabels(), METHODS, strict=True):
        label.set_color(BLUE if key.startswith("GeneRax") else TEAL)
        label.set_fontweight("bold")
    runtime.set_xscale("log")
    runtime.set_xlim(0.35, 47)
    ticks = (0.5, 1, 2, 5, 10, 20, 40)
    runtime.xaxis.set_major_locator(FixedLocator(ticks))
    runtime.set_xticklabels([f"{tick:g}" for tick in ticks])
    runtime.xaxis.set_minor_locator(NullLocator())
    runtime.axvline(40, linewidth=1.2, color="#60768b", linestyle=(0, (3, 3)))
    runtime.annotate(
        "40 min ceiling",
        xy=(40, 1),
        xycoords=("data", "axes fraction"),
        xytext=(0, 7),
        textcoords="offset points",
        ha="right",
        va="bottom",
        color=MUTED,
        fontsize=8.5,
    )

    for axis, title in zip(accuracy, REGIMES, strict=True):
        axis.set_xlim(0, 0.205)
        axis.set_xticks(
            (0, 0.05, 0.10, 0.15, 0.20), ("0", "0.05", "0.10", "0.15", "0.20")
        )
        axis.tick_params(axis="x", labelsize=8.5)
        axis.set_title(title, fontsize=10.5, fontweight="bold", loc="left", pad=8)

    def text(x, y, value, **kwargs):
        return figure.text(x, y, value, **kwargs)

    text(0.034, 0.930, "GeneRax and aioi on SHIROKANE", fontsize=23, fontweight="bold")
    text(
        0.035,
        0.870,
        "12 inputs  ·  72 runs  ·  8 physical cores per run",
        fontsize=11,
        color=MUTED,
    )
    text(0.116, 0.803, "Runtime", fontsize=14, fontweight="bold")
    text(0.436, 0.803, "Across 12 inputs", fontsize=12, fontweight="bold")
    text(0.705, 0.803, "Accuracy on simulated inputs", fontsize=14, fontweight="bold")
    for x, name in [(0.469, "Normal stops"), (0.5435, "Max RAM\n(MiB)"), (0.628, "Total events")]:
        text(x, 0.760, name, ha="center", va="center", fontsize=9, color=MUTED)
    text(0.269, 0.168, "Wall time (min, log scale)", ha="center", fontsize=10.5)
    text(
        0.846,
        0.168,
        "Unrooted normalized RF to generating tree",
        ha="center",
        fontsize=10.5,
    )

    keys = [
        Line2D(
            [],
            [],
            marker="o",
            linestyle="None",
            color=MUTED,
            markersize=5,
            label="Normal stop",
        ),
        Line2D(
            [],
            [],
            marker=">",
            linestyle="None",
            markerfacecolor="white",
            color=MUTED,
            markeredgewidth=1.25,
            markersize=6,
            label="Wall limit, verified tree",
        ),
        Line2D(
            [],
            [],
            marker="|",
            linestyle="None",
            color=INK,
            markeredgewidth=1.35,
            markersize=12,
            label="Median runtime (normal stops) or mean normalized RF",
        ),
    ]
    figure.legend(
        handles=keys,
        loc="lower left",
        bbox_to_anchor=(0.030, 0.102),
        ncol=3,
        frameon=False,
        fontsize=9,
        handletextpad=0.35,
        columnspacing=1.65,
    )
    text(
        0.035,
        0.078,
        "Each accuracy panel has four inputs per method from two generating trees. Lower RF indicates better agreement.",
        fontsize=8.6,
        color=MUTED,
    )
    text(
        0.035,
        0.049,
        "Max RAM is the highest sampled process-tree RSS. Total events sum D, T, visible loss markers and X1 decoded on fixed saved trees after timing.",
        fontsize=8.6,
        color=MUTED,
    )
    text(
        0.035,
        0.020,
        "SHIROKANE mjobs.q, 6 December 2026. GeneRax 2.1.3 and aioi 0.1.47-dev. Data in all-runs.tsv and all-runs-events.tsv.",
        fontsize=8.0,
        color=MUTED,
    )
    return figure


def main():
    rows = load_runs()
    figure = make_figure(rows)
    stem = REPORT / "shirokane-six-model-benchmark-events-ram"
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    event_digest = hashlib.sha256(EVENTS.read_bytes()).hexdigest()
    figure.savefig(
        stem.with_suffix(".pdf"),
        metadata={
            "Title": "GeneRax and aioi on SHIROKANE",
            "Subject": f"Per-run data SHA-256 {digest}. Event data SHA-256 {event_digest}.",
            "CreationDate": None,
        },
    )
    figure.savefig(
        stem.with_suffix(".png"), dpi=200,
        metadata={"Run data SHA-256": digest, "Event data SHA-256": event_digest},
    )
    plt.close(figure)


if __name__ == "__main__":
    main()
