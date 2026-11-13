"""Audit the transfer support study and plot its locked results."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter

from study import (DESIGN, DRAW_COUNT, RESOURCES, T_MODELS, calibrate, compare, grouped, prediction,
                   preserves, read, readout, save, select, sha)

ARMS = ("GeneRax_DTL", "aioi_DTL", "aioi_DTL_gate", "aioi_DTL_support",
        "aioi_DTLX", "aioi_DTLX_gate", "aioi_DTLX_support")
LABELS = ("GeneRax DTL", "aioi DTL", "DTL + family gate", "DTL + event support",
          "aioi DTLX", "DTLX + family gate", "DTLX + event support")
COLORS = ("#63717d", "#356591", "#8ea9c2", "#0d3658", "#38816e", "#98b9af", "#164939")


def audit(work):
    lock = read(work / "development/threshold-lock.json")
    design = read(DESIGN)
    assert sha(DESIGN) == lock["design_sha256"]
    all_rows = {}
    reports = {}
    statuses = {}
    for phase, n in (("development", 360), ("confirmation", 480), ("plant", 139)):
        folder = work / phase
        saved = read(folder / "summary.json")
        rows = [json.loads(line) for line in (folder / "rows.jsonl").read_text().splitlines()]
        expected = [(r["cohort"], r["family"]) for r in read(folder / "manifest.json")]
        assert len(rows) == len(set(expected)) == n
        assert [(r["cohort"], r["family"]) for r in rows] == expected
        for file, name in (("manifest.json", "manifest"), ("rows.jsonl", "rows")):
            assert sha(folder / file) == saved["audit"][name + "_sha256"]
        assert lock["binaries"] == saved["audit"]["binaries"]
        assert saved["audit"]["source_sha256"] == sha(Path(__file__).with_name("study.py"))
        if phase == "development":
            recalculated, rules = calibrate(rows, design)
            assert recalculated == saved["results"] and rules == lock["rules"] == saved["lock"]
        else:
            calculated, paired = readout(rows, lock["rules"])
            assert calculated == saved["results"] and paired == saved["paired"]
        all_rows[phase] = rows
        reports[phase] = saved
        statuses[phase] = dict(Counter(v["status"] for r in rows
                                      for kind in ("ordinary", "component", "support") for v in r[kind].values()))
    return lock["rules"], all_rows, reports, statuses


def threshold_curve(rows):
    groups = grouped(rows)
    negatives, positives = groups["DL"] + groups["DLX"], groups["DTL"] + groups["DTLX"]
    design = read(DESIGN)
    curves = {}
    for model in T_MODELS:
        method = "aioi_" + model
        points = []
        for existence in design["existence_grid"]:
            for direction in design["direction_grid"]:
                thresholds = {model: (existence, direction)}
                fpr = compare(negatives, method + "_support", thresholds)["family_T2_call_rate"]
                recall = compare(positives, method + "_support", thresholds)["recall"]
                points.append({"existence": existence, "direction": direction, "fpr": fpr, "recall": recall})
        baseline = {"fpr": compare(negatives, method, {})["family_T2_call_rate"],
                    "recall": compare(positives, method, {})["recall"]}
        feasible = [p for p in points if p["recall"] >= baseline["recall"]]
        curves[model] = {"grid": points, "ordinary": baseline,
                         "best_at_ordinary_recall": min(feasible, key=lambda p: p["fpr"]) if feasible else None}
    return curves


def results(lock, all_rows, reports, statuses):
    sim, plant = (reports[phase]["results"] for phase in ("confirmation", "plant"))
    thresholds = {m: rule["thresholds"] for m, rule in lock.items()}
    decisions = {}
    resources = {}
    mixed = {}
    cyp = {}
    for m in T_MODELS:
        method, candidate = "aioi_" + m, "aioi_" + m + "_support"
        paired = reports["confirmation"]["paired"][m]
        criteria = {
            "development": lock[m]["eligible"],
            "complete": all(g[candidate]["scheduled"] == g[candidate]["completed"] for g in (*sim.values(), *plant.values())),
            "false_positive_reduction": paired["n"] == 240 and paired["delta"] <= -.03 and paired["ci95"][1] < 0,
            "directional_recall_and_f1": all(preserves(sim[k][method], sim[k][candidate]) for k in T_MODELS),
            "natural_positive_preservation": all(
                prediction(r, candidate, thresholds).get("label") == "correct_direction"
                for r in all_rows["plant"] if r["plant"]["positive"]
                and r["ordinary"][method].get("label") == "correct_direction"),
        }
        decisions[m] = criteria | {"adopt": all(criteria.values())}
        resources[m] = {}
        for phase in ("confirmation", "plant"):
            phase_rows = all_rows[phase]
            timings = {
                "ordinary": [r["ordinary"][method] for r in phase_rows],
                "support": [r["support"][method] for r in phase_rows],
                "family_gate": [select(r["component"], m, 2) for r in phase_rows],
            }
            resources[m][phase] = {
                label: {k: median(r[k] for r in group if r["status"] == "success") for k in RESOURCES}
                for label, group in timings.items()
            }
        eligible = []
        for row in all_rows["confirmation"]:
            a = prediction(row, method, thresholds)
            b = prediction(row, candidate, thresholds)
            if a["status"] == b["status"] == "success" and min(a["T2"][:2]) > 0:
                eligible.append((a["T2"], b["T2"]))
        mixed[m] = {"families": len(eligible), "before": list(map(sum, zip(*(a for a, b in eligible)))),
                    "after": list(map(sum, zip(*(b for a, b in eligible))))}
        row = next(r for r in all_rows["plant"] if r["family"] == "dodder-CYP81Q")
        cyp[m] = {"prediction": prediction(row, candidate, thresholds), "supported_directions": []}
        for split in row["support"][method].get("splits", []):
            for (genes, donor, recipient), n in split["directions"]:
                case = row["plant"]
                if (set(case["recipient_genes"]) <= set(genes) and tuple(recipient) == tuple(case["recipient_species"])
                        and set(donor) <= set(case["donor_species"])):
                    cyp[m]["supported_directions"].append({
                        "daughters": split["daughters"], "donor": donor, "recipient": recipient,
                        "existence": split["transfer_draws"] / DRAW_COUNT, "conditional_direction": n / split["transfer_draws"],
                        "draws": {k: v for k, v in split.items() if k.endswith("_draws")},
                    })
    return {"thresholds": lock, "decisions": decisions, "statuses": statuses,
            "resources": resources, "mixed": mixed, "CYP81Q": cyp,
            "descriptive_confirmation_curve": threshold_curve(all_rows["confirmation"])}


def show_rates(ax, groups, arrays, title, xlabel):
    width = .112
    for j, (label, color) in enumerate(zip(LABELS, COLORS)):
        pos = [i + (j-3)*width for i in range(len(groups))]
        ax.barh(pos, [values[j] for values in arrays], height=.09, color=color, label=label)
    ax.set(yticks=range(len(groups)), yticklabels=groups, title=title, xlabel=xlabel)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.grid(axis="x", alpha=.18)
    ax.spines[["top", "right"]].set_visible(False)


def figures(out, reports, rows, curves):
    sim, plant = (reports[phase]["results"] for phase in ("confirmation", "plant"))
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 6.8), layout="constrained")
    show_rates(axes[0, 0], ("DL", "DLX"),
               [[sim[g][m]["family_T2_call_rate"] or 0 for m in ARMS] for g in ("DL", "DLX")],
               "Transfer-free simulations · 120 families each", "Family T2 false-positive rate  ← lower")
    show_rates(axes[0, 1], ("DTL", "DTLX"),
               [[sim[g][m]["recall"] or 0 for m in ARMS] for g in ("DTL", "DTLX")],
               "Rare-transfer simulations · 120 families each", "Directional T2 recall  higher →")
    show_rates(axes[1, 0], ("Alloteropsis", "Cuscuta"),
               [[plant[g + "_vertical"][m]["family_T2_call_rate"] or 0 for m in ARMS] for g in ("grass", "dodder")],
               "Plant vertical controls · 34 and 100 families", "Family T2 false-positive rate  ← lower")
    show_rates(axes[1, 1], ("Alloteropsis", "Cuscuta"),
               [[plant[g + "_positive"][m]["labels"].get("correct_direction", 0) / plant[g + "_positive"][m]["scheduled"]
                 for m in ARMS] for g in ("grass", "dodder")],
               "Natural HGT · 3 and 2 blocks", "Correct direction  higher →")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=4, frameon=False)
    export(fig, out / "accuracy")

    fig, axes = plt.subplots(1, 3, figsize=(10.6, 4.1), layout="constrained")
    for ax, field, label, scale in zip(axes, RESOURCES,
                                       ("Wall (s)", "CPU (s)", "Peak RSS (MiB)"), (1, 1, 2**20)):
        bounds = []
        for i, arm in enumerate(ARMS):
            if arm.endswith("_gate"):
                group = [select(r["component"], arm[5:-5], 2) for r in rows]
            elif arm.endswith("_support"):
                group = [r["support"][arm.removesuffix("_support")] for r in rows]
            else:
                group = [r["ordinary"][arm] for r in rows]
            values = [r[field] / scale for r in group if r["status"] == "success"]
            stats = boxplot_stats(values, whis=1.5)[0]
            bounds.extend((stats["whislo"], stats["whishi"]))
            artists = ax.bxp([stats], positions=[i], orientation="horizontal", showfliers=False,
                             patch_artist=True, manage_ticks=False)
            artists["boxes"][0].set(facecolor=COLORS[i], alpha=.7)
        pad = (max(bounds)-min(bounds))*.06
        ax.set(xlim=(max(0, min(bounds)-pad), max(bounds)+pad), xlabel=label+"  ← lower",
               yticks=range(len(ARMS)), yticklabels=LABELS if ax is axes[0] else [])
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=.18)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Full inference and support reporting · 480 simulation families")
    export(fig, out / "resources")

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.5), layout="constrained", sharey=True)
    for i, (ax, model) in enumerate(zip(axes, T_MODELS)):
        grid = curves[model]["grid"]
        ordinary = curves[model]["ordinary"]
        levels = sorted({p["fpr"] for p in grid})
        frontier = [max(p["recall"] for p in grid if p["fpr"] <= level) for level in levels]
        color = COLORS[(3, 6)[i]]
        ax.step(levels, frontier, where="post", color=color, label="Support threshold grid")
        ax.scatter(ordinary["fpr"], ordinary["recall"], marker="D", color=COLORS[0], label="Ordinary aioi")
        ax.set(title=model, xlabel="Family T2 false-positive rate  ← lower")
        if i == 0:
            ax.set_ylabel("Directional T2 recall  higher →")
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.grid(alpha=.18)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(loc="lower right", frameon=False, fontsize=8)
    export(fig, out / "threshold-curve")


def export(fig, stem):
    for ext in (".png", ".pdf"):
        fig.savefig(stem.with_suffix(ext), dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lock, rows, reports, statuses = audit(args.work)
    result = results(lock, rows, reports, statuses)
    args.output.mkdir(parents=True, exist_ok=True)
    save(args.output / "decision.json", result)
    figures(args.output, reports, rows["confirmation"], result["descriptive_confirmation_curve"])
    for phase in reports:
        for name in ("manifest.json", "rows.jsonl", "summary.json"):
            payload = (args.work / phase / name).read_bytes()
            (args.output / f"{phase}-{name}.gz").write_bytes(gzip.compress(payload, mtime=0))
    save(args.output / "threshold-lock.json", lock)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
