"""Report labelled natural-HGT recovery and vertical-control false positives."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binomtest


METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
MODES = ("fixed", "search")


def score(family, row):
    if row["status"] != "success":
        return "unscored"
    events = row["transfers"]
    if "T" not in row["method"].split("_")[-1] and events:
        raise ValueError(f"{row['method']} emitted transfer in a model without T")
    donor, recipient, targets = (set(family[key]) for key in ("donor_species", "recipient_species", "recipient_genes"))
    if not donor:
        return "false_positive" if events else "no_transfer"
    for event in events:
        transferred = set(event["genes"]) & targets
        target_species = {family["gene_species"][gene] for gene in transferred}
        if set(event["donor"]) <= donor and set(event["recipient"]) == recipient and target_species == recipient:
            return "correct_direction"
    if any(set(event["donor"]) <= recipient and set(event["recipient"]) <= donor for event in events):
        return "reverse_direction"
    return "other_transfer" if events else "no_transfer"


def gather(pairs):
    rows = []
    for inputs, outputs in pairs:
        manifest = json.loads((inputs / "manifest.json").read_text())
        raw = [json.loads(line) for line in (outputs / "results.jsonl").read_text().splitlines()]
        keyed = {(row["family"], row["method"], row["mode"]): row for row in raw}
        if len(keyed) != len(raw):
            raise ValueError("Duplicate family/method/mode observations")
        for family in manifest["families"]:
            name = family["family"]
            family["gene_species"] = json.loads((inputs / name / "mapping.json").read_text())
            for method in METHODS:
                for mode in MODES:
                    observation = keyed.pop((name, method, mode), {"status": "missing"})
                    rows.append({"cohort": manifest["cohort"], "family": name, "method": method, "mode": mode,
                                 "label": "positive" if family["donor_species"] else "vertical",
                                 "status": observation["status"],
                                 "score": score(family, observation | {"method": method}),
                                 "transfer_count": len(observation["transfers"]) if "transfers" in observation else None,
                                 **{key: observation.get(key) for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes",
                                    "total_evaluations", "history_sha256", "gene_tree_sha256", "validation_error")}})
        if keyed:
            raise ValueError("Unregistered outcomes")
    return rows


def summarize(rows):
    summary = []
    for cohort in ("grass", "dodder"):
        for mode in MODES:
            for method in METHODS:
                for label, metric, hit in (("positive", "recall", "correct_direction"),
                                           ("vertical", "fpr", "false_positive")):
                    group = [row for row in rows if (row["cohort"], row["mode"], row["method"], row["label"]) ==
                             (cohort, mode, method, label)]
                    if not group:
                        continue
                    scores = Counter(row["score"] for row in group)
                    statuses = Counter(row["status"] for row in group)
                    observed = statuses["success"]
                    total = len(group)
                    denominator = total if metric == "recall" else observed
                    successes = scores[hit]
                    interval = binomtest(successes, denominator).proportion_ci() if denominator else None
                    summary.append({"cohort": cohort, "mode": mode, "method": method, "metric": metric,
                                    "numerator": successes, "denominator": denominator,
                                    "scheduled": total, "completed": observed,
                                    "rate": successes / denominator if denominator else None,
                                    "ci95": [interval.low, interval.high] if interval is not None else None,
                                    "all_scheduled_bounds": [successes / total, (successes + total - observed) / total],
                                    "statuses": dict(statuses), "scores": dict(scores)})
    return summary


def plot(summary, output, *, search_only=False):
    names = {"grass": "Alloteropsis", "dodder": "Cuscuta"}
    metrics = ("recall", "fpr")
    if search_only:
        panels = [[(cohort, metric, "search") for metric in metrics] for cohort in names]
        stem = "natural-hgt-search-recall-fpr"
    else:
        panels = [[(cohort, metric, mode) for mode in MODES] for cohort in names for metric in metrics]
        stem = "natural-hgt-recall-fpr"
    fig, axes = plt.subplots(len(panels), 2, figsize=(12.4, 6.4 if search_only else 10.5))
    colors = ["#596573", "#24538e", "#596573", "#596573", "#3a7e67", "#b64c37"]
    lookup = {(item["cohort"], item["metric"], item["mode"], item["method"]): item for item in summary}
    for r, row in enumerate(panels):
        for j, (cohort, metric, mode) in enumerate(row):
            ax = axes[r, j]
            for i, (method, color) in enumerate(zip(METHODS, colors)):
                item = lookup.get((cohort, metric, mode, method))
                if item is None or item["rate"] is None:
                    ax.text(.02, i, "unavailable", va="center", color="#555b62", fontsize=9)
                    continue
                rate, (lo, hi) = item["rate"], item["ci95"]
                ax.barh(i, rate, height=.57, color=color, alpha=.89)
                if "T" in method.split("_")[1]:
                    ax.errorbar(rate, i, xerr=[[max(0, rate-lo)], [max(0, hi-rate)]], fmt="o", markersize=3,
                                color="#252a30", linewidth=1.0, capsize=2)
                else:
                    ax.plot(rate, i, "o", markersize=3, color="#596573")
                missing = "" if item["scheduled"] == item["completed"] else f" ({item['completed']}/{item['scheduled']} done)"
                ax.text(1.025, i, f"{item['numerator']}/{item['denominator']}" + missing, va="center", fontsize=8.5)
            ax.set_xlim(-.023, 1.19)
            ax.set_ylim(len(METHODS)-.45, -.55)
            ax.set_yticks(range(len(METHODS)), [label.replace("_", " ") for label in METHODS] if j == 0 else [])
            ax.set_xticks([0, .25, .5, .75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
            ax.set_axisbelow(True)
            ax.grid(axis="x", color="#e3e7ec", linewidth=.8)
            for spine in ax.spines.values():
                spine.set_visible(False)
            criterion = "Directed transfer recall (higher is better)" if metric == "recall" else "Vertical-control FPR (lower is better)"
            ax.set_title(f"{names[cohort]}  ·  {criterion}", fontsize=10.2, loc="left", pad=7)
    if search_only:
        fig.text(.09, .885, "Full gene-tree search", fontsize=13, weight="bold")
    else:
        fig.text(.25, .932, "Fixed rooted gene tree", ha="center", fontsize=13, weight="bold")
        fig.text(.73, .932, "Full gene-tree search", ha="center", fontsize=13, weight="bold")
    fig.suptitle("Recovering natural plant horizontal gene transfers", x=.09, y=.98, ha="left", fontsize=19, weight="bold")
    fig.text(.09, .02, "Bars show fractions. Whiskers show nominal 95% binomial intervals for T-enabled methods. DL/DLX cannot emit T.", fontsize=9.2)
    fig.subplots_adjust(left=.15, right=.98, bottom=.09 if search_only else .073,
                        top=.82 if search_only else .895, wspace=.14, hspace=.45)
    fig.savefig(output / f"{stem}.png", dpi=180, facecolor="white")
    fig.savefig(output / f"{stem}.pdf", facecolor="white")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--run", nargs=2, type=Path, action="append", required=True, metavar=("INPUTS", "RESULTS"))
    args = p.parse_args()
    rows = gather(args.run)
    summary = summarize(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "natural-hgt-run-status.tsv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "natural-hgt-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    plot(summary, args.output)
    plot(summary, args.output, search_only=True)


if __name__ == "__main__":
    main()
