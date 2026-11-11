"""Summarize and verify the DCS and copy-split trials."""

import argparse
from collections import Counter
from functools import cache
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from Bio import Phylo
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def split(a, b):
    return frozenset((frozenset(a), frozenset(b)))


def possible_splits(tree, eta):
    """All daughter partitions reachable through positive X1 channel terms."""
    @cache
    def tips(node):
        if node.is_terminal():
            return frozenset((node.name,))
        return frozenset.union(*(tips(child) for child in node.clades))

    @cache
    def inside(node):
        if node.is_terminal():
            return frozenset()
        left, right = node.clades
        possible = set()
        if eta < 1 or (left.is_terminal() and right.is_terminal()):
            possible.update(inside(left), inside(right), (split(tips(left), tips(right)),))
        if eta > 0:
            for child, other in ((left, right), (right, left)):
                if not child.is_terminal():
                    for a, b in (child.clades, child.clades[::-1]):
                        possible.update(inside(a), inside(b), inside(other),
                                        (split(tips(a), tips(other)), split(tips(a) | tips(other), tips(b))))
        return frozenset(possible)

    return inside(tree.root)


def features(rows, branch):
    return {tuple(tuple(x) for x in row[:3 if branch else 2]) for row in rows}


def scores(rows, cases, branch):
    totals = []
    for row in rows:
        base, selected = (features(row["result"][k]["duplications"], branch) for k in ("baseline", "selected"))
        truth = features(cases[row["family"]]["truth"], branch)
        assert len(base) == len(selected)
        totals.append([len(base & truth), len(selected & truth), len(base), len(truth)])
    values = np.asarray(totals, dtype=int)
    count = values.sum(axis=0)
    draws = np.random.default_rng(911261110).integers(len(rows), size=(10000, len(rows)))
    sums = values[draws].sum(axis=1)
    answer = {}
    for name, index in (("precision", 2), ("recall", 3)):
        denom = int(count[index])
        delta = np.divide(sums[:, 1] - sums[:, 0], sums[:, index],
                          where=sums[:, index] > 0, out=np.full(len(sums), np.nan))
        answer[name] = {"baseline": int(count[0]), "candidate": int(count[1]), "denominator": denom,
                        "difference": float((count[1] - count[0]) / denom),
                        "paired_ci95": np.nanquantile(delta, [.025, .975]).tolist()}
    return answer


def describe(row, case, tree_path):
    a, b = ([gene for gene, track in case["tracks"].items() if track == i] for i in (0, 1))
    expected = split(a, b)
    tree = Phylo.read(tree_path, "newick")
    answer = {"family": row["family"], "expected_in_G": expected in possible_splits(tree, 0)}
    for stage, data in row["result"].items():
        if data is None:
            continue
        legal = possible_splits(tree, data["eta"])
        exact = data["exact_D"]["best"]
        other = data["other"]["best"]
        assert data["exact_D"]["draws"] + data["other"]["draws"] == data["sampled"]
        for key in ("exact_D", "other", "other_with_visible_T", "other_with_X"):
            best = data[key]["best"]
            if best:
                assert all(split(a, b) in legal for a, b, _ in best["duplications"])
        assert not exact or expected in legal
        answer[stage] = {k: data[k] for k in ("D_rate", "T_rate", "L_rate", "eta", "summed_reconciliation")}
        answer[stage].update(structurally_possible=expected in legal, exact_D_draws=data["exact_D"]["draws"],
                             exact_D_best_sampled=exact["log_weight"] if exact else None,
                             exact_D_maximum=data["exact_D_maximum"])
        assert data["exact_D_maximum"] is None or expected in legal
        for key in ("other", "other_with_visible_T", "other_with_X"):
            option = data[key]["best"]
            answer[stage][key + "_best"] = option["log_weight"] if option else None
        best_d = data["exact_D_maximum"]
        answer[stage]["exact_minus_unconstrained"] = (
            best_d - data["best_unconstrained"]["log_weight"] if best_d is not None else None)
    return answer


def plot(diagnostics, out):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.8, 4.25), layout="constrained",
                                     gridspec_kw={"width_ratios": [1.05, 1]})
    stages = ("fitted", "duplication_floor", "DL_positive", "interior")
    positions = np.arange(len(stages))
    counts = [sum(r[stage]["structurally_possible"] for r in diagnostics) for stage in stages]
    finite = [sum(r[stage]["exact_D_maximum"] is not None for r in diagnostics) for stage in stages]
    for offset, values, color, label in (
        (-.18, counts, "#496e8b", "Copy split reachable in latent H"),
        (.18, finite, "#b25d35", "Positive weight for the labeled D"),
    ):
        bars = left.bar(positions + offset, values, width=.34, color=color, label=label)
        left.bar_label(bars, padding=2, fontsize=9)
    left.set(ylim=(0, 27), yticks=[0, 5, 10, 15, 20, 23], ylabel="Families out of 23",
             xticks=positions, xticklabels=("Fitted", "D raised", "D + L raised", "Interior"))
    left.legend(frameon=False, loc="upper left", fontsize=8)
    left.set_title("Availability of the labeled WGD split", loc="left")

    interior = [r["interior"] for r in diagnostics if r["interior"]["exact_D_maximum"] is not None]
    gaps = [[r["exact_minus_unconstrained"] for r in interior]]
    for key in ("other_with_visible_T_best", "other_with_X_best"):
        gaps.append([r["exact_D_maximum"] - r[key] for r in interior if r[key] is not None])
    boxes = right.boxplot(gaps, orientation="horizontal", whis=1.5, showfliers=False, patch_artist=True,
                          tick_labels=[f"{label} (n={len(data)})" for label, data in
                                       zip(("Unconstrained maximum", "Best sampled T history", "Best sampled X history"), gaps)])
    for box in boxes["boxes"]:
        box.set(facecolor="#dce7ee", edgecolor="#496e8b")
    for line in boxes["medians"]:
        line.set(color="#263d4c", linewidth=1.4)
    for pos, data in enumerate(gaps, 1):
        middle = median(data)
        right.annotate(f"{middle:.2f}", (middle, pos), xytext=(6, 6), textcoords="offset points", fontsize=9)
    extent = min(float(min(line.get_xdata())) for line in boxes["whiskers"])
    right.set_xlim(extent - .4, .3)
    right.axvline(0, color="#72787c", linewidth=1)
    right.set_xlabel("D-constrained minus alternative log weight (nats)\nHigher favors the labeled duplication →")
    right.set_title("Likelihood gap with D, T and L positive", loc="left")
    right.invert_yaxis()
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y" if ax is left else "x", color="#e5e9ec", linewidth=.8)
    fig.suptitle("Yeast WGD with one observed copy per species", fontsize=15, fontweight="bold")
    for ext in ("png", "pdf"):
        fig.savefig(out / f"dcs-masked-diagnosis.{ext}", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("yeast_cache", type=Path)
    parser.add_argument("yeast_inputs", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.base / "manifest.json").read_text())
    synthetic = {r["family"]: r for r in manifest["cases"]}
    with ZipFile(args.yeast_inputs) as zipped:
        yeast = {r["family"]: r for r in json.loads(zipped.read("manifest.json"))["families"]}
    original = load_rows(args.base / "probe.jsonl")
    fits = load_rows(args.base / "fit.jsonl")
    trials = [r for r in original if r["kind"] == "rerank"]
    status = Counter(r["status"] for r in trials)
    assert {r["family"] for r in trials} == synthetic.keys() | yeast.keys()
    assert len(trials) == len(synthetic) + len(yeast)
    complete = [r for r in trials if r["status"] == "success"]
    stats = {}
    for group in ("0.0", "0.2", "full", "masked"):
        rr = [r for r in complete if r["group"] == group]
        out = {"families": len(rr), "changed": sum(r["result"]["changed"] for r in rr),
               "families_with_differing_DCS_in_band": sum(r["result"]["different_dcs_in_band"] > 0 for r in rr),
               "median_probe_wall_s": median(r["wall_seconds"] for r in rr),
               "max_probe_rss_bytes": max(r["peak_rss_bytes"] for r in rr)}
        for row in rr:
            result = row["result"]
            assert len(result["selected"]["duplications"]) == len(result["baseline"]["duplications"])
            assert result["selected"]["log_weight"] - result["baseline"]["log_weight"] >= -.25000001
            if group == "masked":
                assert result["selected"] == result["baseline"] and not result["different_dcs_in_band"]
        if group in ("0.0", "0.2"):
            out.update(split=scores(rr, synthetic, False), split_and_branch=scores(rr, synthetic, True))
        stats[group] = out
    stats["synthetic_combined"] = {
        "split": scores([r for r in complete if r["family"] in synthetic], synthetic, False),
        "split_and_branch": scores([r for r in complete if r["family"] in synthetic], synthetic, True)}
    first = {r["family"]: r for r in original if r["kind"] == "diagnose"}
    followup = load_rows(args.base / "diagnostics-followup.jsonl")
    assert set(first) == {r["family"] for r in followup} == {f for f, c in yeast.items() if c["mode"] == "masked"}
    diagnostics = []
    for row in followup:
        if row["status"] != "success":
            continue
        name = row["family"]
        for stage in ("fitted", "duplication_floor"):
            previous = first[name]["result"][stage]
            assert {key: row["result"][stage][key] for key in previous} == previous
        path = args.yeast_cache / "results" / name / "aioi_DTLX" / "aioi.gene_tree.nwk"
        diagnostics.append(describe(row, yeast[name], path))
    args.out.mkdir(parents=True, exist_ok=True)
    result = {"fit_status": dict(Counter(r["status"] for r in fits)), "rerank_status": dict(status),
              "diagnostic_status": dict(Counter(r["status"] for r in followup)), "rerank": stats,
              "expected_in_G": sum(r["expected_in_G"] for r in diagnostics), "diagnosis": diagnostics}
    (args.out / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    plot(diagnostics, args.out)


if __name__ == "__main__":
    main()
