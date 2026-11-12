"""Verify the family ledger, summarize counts and render the comparison."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np

METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX",
           "DTLX_neutral", "DTLX_synteny")
LABELS = ("GR DL", "GR DTL", "aioi DL", "aioi DLX", "aioi DTL", "aioi DTLX", "Neutral", "+ Synteny")
COLORS = ("#a06437", "#b87942", "#536b8b", "#577b92", "#547c9d", "#385672", "#7b6887", "#177568")
METRICS = ("precision", "recall", "f1", "fpr")
SCOPES = ("sim_full", "sim_masked", "yeast_full", "yeast_masked")
TITLES = ("Simulated · full copies", "Simulated · one copy per species",
          "Yeast · full copies", "Yeast · one copy per species")


def rates(counts):
    tp, fp, fn, tn = np.moveaxis(np.asarray(counts, dtype=float), -1, 0)
    denominators = (tp + fp, tp + fn, 2 * tp + fp + fn, fp + tn)
    out = []
    for top, bottom in zip((tp, tp, 2 * tp, fp), denominators, strict=True):
        out.append(np.divide(top, bottom, out=np.full_like(top, np.nan), where=bottom > 0))
    return np.stack(out, axis=-1)


def optional(x):
    return float(x) if np.isfinite(x) else None


def intervals(boot):
    intervals = []
    for i in range(boot.shape[-1]):
        defined = boot[..., i]
        defined = defined[np.isfinite(defined)]
        intervals.append(np.quantile(defined, [.025, .975]).tolist() if len(defined) else None)
    return intervals


def split_keys(splits):
    return {frozenset(frozenset(side) for side in pair) for pair in splits}


def cohort(rows, rng):
    scheduled = len(rows)
    common = [r for r in rows if all(r["methods"][m]["status"] == "success" for m in METHODS)]
    status = {m: dict(Counter(r["methods"][m]["status"] for r in rows)) for m in METHODS}
    ctx = Counter(r["context"]["status"] for r in rows)
    if not common:
        return {"scheduled": scheduled, "common": 0, "status": status, "context_status": dict(ctx)}
    data = np.asarray([[r["methods"][m]["score"]["heldout"] for m in METHODS] for r in common])
    strata = sorted({r["stratum"] for r in common})
    draw = np.concatenate([
        rng.choice([i for i, r in enumerate(common) if r["stratum"] == stratum],
                   size=(10000, sum(r["stratum"] == stratum for r in common)), replace=True)
        for stratum in strata], axis=1)
    boot = rates(data[draw].sum(axis=1))
    all_data = np.asarray([[r["methods"][m]["score"]["all"] for m in METHODS] for r in common])
    all_boot = rates(all_data[draw].sum(axis=1))
    summed = data.sum(axis=0)
    point = rates(summed)
    anchors = [r for r in common if r["context"]["anchor"]]
    anchor_info = {kind: {"count": sum(r["context"]["anchor"][2] == kind for r in anchors),
                          "correct": sum(r["context"]["anchor"][2] == kind and
                                         r["methods"]["DTLX_synteny"]["score"]["anchor_correct"]
                                         for r in anchors)}
                   for kind in ("D", "other")}
    rows_by_method = {}
    for i, method in enumerate(METHODS):
        values = [r["methods"][method] for r in common]
        counts_all = np.sum([r["score"]["all"] for r in values], axis=0)
        exact = np.sum([r["score"]["exact_D"] for r in values], axis=0)
        info = dict(counts=summed[i].tolist(), ci95=dict(zip(METRICS, intervals(boot[:, i]), strict=True)),
                    metrics=dict(zip(METRICS, map(optional, point[i]), strict=True)),
                    all_counts=counts_all.tolist(),
                    all_metrics=dict(zip(METRICS, map(optional, rates(counts_all)), strict=True)),
                    all_ci95=dict(zip(METRICS, intervals(all_boot[:, i]), strict=True)),
                    exact_D=exact.tolist())
        if "wall_seconds" in values[0]:
            for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes"):
                v = [r[key] for r in values]
                info[key] = {"median": float(np.median(v)), "max": max(v)}
        if "directional_T" in values[0]["score"]:
            tp, fp, fn = map(int, np.sum([r["score"]["directional_T"] for r in values], axis=0))
            info["directional_T"] = {"tp": tp, "fp": fp, "fn": fn,
                                     "f1": 2 * tp / (2 * tp + fp + fn) if tp or fp or fn else None}
        tree = values[0].get("tree_accuracy", values[0].get("fixed_G"))
        if tree:
            trees = [r.get("tree_accuracy", r.get("fixed_G")) for r in values]
            info["nRF_mean"] = float(np.mean([t["unrooted_rf_normalized"] for t in trees]))
            info["root_correct"] = sum(bool(t["root_correct"]) for t in trees)
        rows_by_method[method] = info
    diff = {}
    synteny = METHODS.index("DTLX_synteny")
    for control in ("DTLX_neutral", "aioi_DTLX", "aioi_DL", "GeneRax_DL", "GeneRax_DTL"):
        i = METHODS.index(control)
        diff[control] = {"delta": dict(zip(METRICS, map(optional, point[synteny] - point[i]), strict=True)),
                         "ci95": dict(zip(METRICS, intervals(boot[:, synteny] - boot[:, i]), strict=True))}
    return dict(scheduled=scheduled, common=len(common), status=status, context_status=dict(ctx), anchors=anchor_info,
                changed_D=sum(split_keys(r["methods"]["DTLX_synteny"]["score"]["d_splits"]) !=
                              split_keys(r["methods"]["DTLX_neutral"]["score"]["d_splits"]) for r in common),
                positive_gap_nats=[r["methods"]["DTLX_synteny"]["profile"]["log_odds_for_D_to_tie"]
                                   for r in common if r["methods"]["DTLX_synteny"]["profile"]],
                context_wall_seconds={"median": float(np.median([r["context"]["wall_seconds"] for r in common])),
                                      "max": max(r["context"]["wall_seconds"] for r in common)},
                methods=rows_by_method, differences=diff)


def render(scopes, summary, output):
    pretty = ("D precision ↑", "D recall ↑", "D F1 ↑", "D false-positive rate ↓")
    fig, axes = plt.subplots(4, 4, figsize=(16.2, 11), sharey=True)
    for col, (scope, title) in enumerate(zip(SCOPES, TITLES, strict=True)):
        data = summary[scope]
        for row, (metric, label) in enumerate(zip(METRICS, pretty, strict=True)):
            ax = axes[row, col]
            for i, (name, color) in enumerate(zip(METHODS, COLORS, strict=True)):
                values = data["methods"][name]
                mid, ci = values["metrics"][metric], values["ci95"][metric]
                if mid is not None:
                    if ci:
                        ax.vlines(i, *[100 * x for x in ci], color=color, lw=1.4)
                    ax.plot(i, 100 * mid, "o", color=color, ms=5)
            ax.set_xlim(-.55, len(METHODS) - .45)
            ax.set_ylim(-3, 103)
            if row == 3:
                ax.set_xticks(range(len(METHODS)), LABELS, rotation=42, ha="right")
            else:
                ax.set_xticks([])
            ax.grid(axis="y", alpha=.25)
            if col == 0:
                ax.set_ylabel(label + " (%)")
            if row == 0:
                tp, fp, fn, tn = data["methods"][METHODS[0]]["counts"]
                ax.set_title(f"{title}\n{data['common']}/{data['scheduled']} cases · {tp + fn} D / {fp + tn} other pairs",
                             fontsize=9)
            if metric == "precision" and all(data["methods"][m]["metrics"][metric] is None for m in METHODS):
                ax.text(.5, .5, "No predicted D pairs", transform=ax.transAxes, ha="center", color="#666666")
    fig.suptitle("Duplication calls on pairs withheld from the synteny evidence\nPooled counts and paired family bootstrap 95% intervals", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, .945))
    fig.savefig(output / "duplication-accuracy.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(16.3, 5.1))
    wall_methods = [m for m in METHODS if m != "DTLX_neutral"]
    for ax, scope, title in zip(axes, SCOPES, TITLES, strict=True):
        records = scopes[scope]
        common = [r for r in records if all(r["methods"][m]["status"] == "success" for m in METHODS)]
        values = [[r["methods"][m]["wall_seconds"] for r in common] for m in wall_methods]
        stats = boxplot_stats(values, whis=1.5)
        artists = ax.bxp(stats, showfliers=False, patch_artist=True)
        for box, color in zip(artists["boxes"], [c for i, c in enumerate(COLORS) if i != 6], strict=True):
            box.set(facecolor=color, alpha=.65)
        ax.set_title(title, fontsize=10)
        ax.set_ylabel("Wall time (s) ↓")
        ax.set_ylim(0, max(s["whishi"] for s in stats) * 1.08)
        ax.set_xticks(range(1, len(values) + 1), [label for i, label in enumerate(LABELS) if i != 6], rotation=42, ha="right")
        ax.grid(axis="y", alpha=.25)
    fig.suptitle("Ordinary search and LOCUSKIT-assisted decoding\nLinear wall time, 1.5 IQR whiskers, including per-family context extraction")
    fig.tight_layout(rect=(0, 0, 1, .9))
    fig.savefig(output / "runtime.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 5.2), sharey=True)
    for ax, scope, title in zip(axes, SCOPES[2:], TITLES[2:], strict=True):
        data = summary[scope]
        for i, (name, color) in enumerate(zip(METHODS, COLORS, strict=True)):
            info = data["methods"][name]
            value, ci = info["all_metrics"]["f1"], info["all_ci95"]["f1"]
            if value is not None:
                if ci:
                    ax.vlines(i, *[100 * x for x in ci], color=color, lw=1.5)
                ax.plot(i, 100 * value, "o", color=color, ms=6)
        tp, fp, fn, tn = data["methods"][METHODS[0]]["all_counts"]
        ax.set_title(f"{title}\n{tp + fn} different-copy / {fp + tn} same-copy pairs", fontsize=10)
        ax.set_ylim(-3, 103)
        ax.set_xlim(-.5, len(METHODS) - .5)
        ax.set_xticks(range(len(METHODS)), LABELS, rotation=42, ha="right")
        ax.grid(axis="y", alpha=.25)
    axes[0].set_ylabel("D F1 (%) ↑")
    fig.suptitle("Yeast WGD copy recovery on all labeled pairs\nIncludes the pairs used as synteny input")
    fig.tight_layout(rect=(0, 0, 1, .90))
    fig.savefig(output / "yeast-all-pairs.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((args.run / "manifest.json").read_text())
    cases = {c["family"]: c for c in manifest["cases"]}
    rows = [json.loads(line) for line in (args.run / "results.jsonl").read_text().splitlines()]
    assert len(cases) == len(rows) and {r["family"] for r in rows} == cases.keys()
    for row in rows:
        assert len(row["methods"]) == len(METHODS)
        row["methods"] = {m["method"]: m for m in row["methods"]}
        assert row["methods"].keys() == set(METHODS)
        assert row["stratum"] == cases[row["family"]]["stratum"]
    scopes = {s: [r for r in rows if r["stratum"].startswith(s)] for s in SCOPES}
    scopes["sim_combined"] = scopes["sim_full"] + scopes["sim_masked"]
    for stratum in sorted({r["stratum"] for r in scopes["sim_combined"]}):
        scopes[stratum] = [r for r in rows if r["stratum"] == stratum]
    rng = np.random.default_rng(110612411)
    summary = {s: cohort(r, rng) for s, r in scopes.items()}
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    with (output / "family-results.tsv").open("w", newline="") as stream:
        columns = ["family", "stratum", "method", "status", "anchor", "heldout_tp", "heldout_fp",
                   "heldout_fn", "heldout_tn", "wall_s", "cpu_s", "peak_rss_bytes"]
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(columns)
        for row in rows:
            for method, result in row["methods"].items():
                anchor = row["context"].get("anchor")
                writer.writerow([row["family"], row["stratum"], method, result["status"],
                                 anchor[2] if anchor else "", *result.get("score", {}).get("heldout", [""] * 4),
                                 result.get("wall_seconds"), result.get("cpu_seconds"), result.get("peak_rss_bytes")])
    render(scopes, summary, output)


if __name__ == "__main__":
    main()
