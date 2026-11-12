"""Verify held-out normal-search inventory and compare paired false positives."""
import argparse
from collections import Counter
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

from Bio import Phylo
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import METHODS


def topology(path):
    tree = Phylo.read(StringIO(path.read_text()), "newick")
    leaves = frozenset(leaf.name for leaf in tree.get_terminals())
    rooted = {
        frozenset(leaf.name for leaf in node.get_terminals())
        for node in tree.get_nonterminals() if node is not tree.root
    }
    unrooted = {
        min(tuple(sorted(part)), tuple(sorted(leaves - part)))
        for part in rooted if len(leaves - part) >= 2
    }
    return rooted, unrooted


def interval(only_dtl, only_dtlx, n):
    if not n:
        return None
    # Simultaneous marginal Clopper–Pearson intervals with Bonferroni
    # coverage give a conservative interval for their paired difference.
    a, b = [binomtest(k, n).proportion_ci(.975, method="exact") for k in (only_dtl, only_dtlx)]
    return [max(-1.0, a.low - b.high), min(1.0, a.high - b.low)]


def summarize(root, cohort):
    manifest = json.loads((root / "prepared" / cohort / "manifest.json").read_text())
    result = root / f"{cohort}-results"
    rows = [json.loads(line) for line in (result / "results.jsonl").read_text().splitlines()]
    families = [family["family"] for family in manifest["families"]]
    n = len(families)
    observed = {}
    for row in rows:
        key = row["family"], row["method"]
        if key in observed or key[0] not in families or key[1] not in METHODS or row["mode"] != "search":
            raise ValueError(f"Unexpected normal-search slot {key}")
        observed[key] = row

    counts = {}
    for method in METHODS:
        selected = [observed.get((family, method), {"status": "missing"}) for family in families]
        statuses = Counter(row["status"] for row in selected)
        success = statuses["success"]
        positives = sum(bool(row["transfers"]) for row in selected if row["status"] == "success")
        estimate = binomtest(positives, success).proportion_ci(.95, method="exact") if success else None
        resource_medians = {
            metric: median(row[metric] for row in selected if row["status"] == "success")
            for metric in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
        } if success else None
        counts[method] = {
            "statuses": dict(statuses), "false_positives": positives, "completed": success,
            "scheduled": n, "completed_fpr": positives / success if success else None,
            "completed_fpr_exact_95_percent_interval": [estimate.low, estimate.high] if estimate else None,
            "scheduled_fpr_range": [positives / n, (positives + n - success) / n],
            "completed_resource_medians": resource_medians,
        }

    pair = Counter()
    discordances = []
    for family in families:
        left = observed.get((family, "aioi_DTL"), {})
        right = observed.get((family, "aioi_DTLX"), {})
        if left.get("status") != "success" or right.get("status") != "success":
            pair["incomplete"] += 1
            continue
        lhs, rhs = bool(left["transfers"]), bool(right["transfers"])
        paths = [result / family / "search" / method for method in ("aioi_DTL", "aioi_DTLX")]
        dtl, dtlx = [topology(path / "aioi.gene_tree.nwk") for path in paths]
        relation = ("same_rooted" if dtl[0] == dtlx[0] else
                    "changed_root_only" if dtl[1] == dtlx[1] else "changed_unrooted")
        pair["complete"] += 1
        pair[f"{relation}:DTL={int(lhs)}:DTLX={int(rhs)}"] += 1
        if lhs != rhs:
            pair["DTL_only" if lhs else "DTLX_only"] += 1
            fit = json.loads((paths[1] / "aioi.run.json").read_text())["model"]
            discordances.append({
                "family": family, "relation": relation, "dtlx_eta": fit["eta"],
                "dtlx_rates": fit["dtl_parameters"], "dtl_transfers": left["transfers"],
                "dtlx_transfers": right["transfers"],
            })
    a, b, size = pair["DTL_only"], pair["DTLX_only"], pair["complete"]
    return {
        "cohort": cohort, "families": n, "methods": counts, "paired_counts": dict(pair),
        "fpr_reduction_completed": (a - b) / size if size else None,
        "fpr_reduction_conservative_95_percent_interval": interval(a, b, size),
        "fpr_reduction_scheduled_worst_best": [
            (a - b - pair["incomplete"]) / n, (a - b + pair["incomplete"]) / n,
        ],
        "mcnemar_exact_two_sided_p": binomtest(a, a + b, .5).pvalue if a + b else 1.0,
        "discordances": discordances,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    reports = [summarize(args.root, cohort) for cohort in ("grass", "dodder")]
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
