"""Score the single-anchor benchmark using genes disjoint from the evidence."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

from synteny_anchor_benchmark import cross_pairs

ARMS = ("baseline", "neutral", "anchored")


def load_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def whole_splits(splits):
    return {frozenset((frozenset(a), frozenset(b))) for a, b in splits}


def paired_intervals(tables):
    values = np.asarray([list(row) for row in tables], dtype=int)
    draws = np.random.default_rng(812611120).integers(len(values), size=(10000, len(values)))
    totals = values[draws].sum(axis=1)
    interval = {}
    for metric, left, right in (("precision", 1, 3), ("recall", 4, 4)):
        valid = (totals[:, left] > 0) & (totals[:, right] > 0)
        clean = totals[valid]
        diffs = clean[:, 2] / clean[:, right] - clean[:, 0] / clean[:, left]
        interval[metric] = np.quantile(diffs, [.025, .975]).tolist() if len(diffs) else None
    return interval


def summarize(rows, cases):
    counts = {arm: Counter() for arm in ARMS}
    statuses = Counter(r["status"] for r in rows)
    tables, margins = [], []
    changed_d = anchors = infeasible_d = 0
    measured = []
    for row in rows:
        if row["status"] != "success":
            continue
        measured.append(row)
        case = cases[row["family"]]
        anchor = case["anchor"]
        anchors += anchor is not None
        allowed = set(case["genes"]) - (set(anchor[:2]) if anchor else set())
        true = cross_pairs(case["truth"])
        heldout_true = {pair for pair in true if set(pair) <= allowed}
        observed = row["output"]
        if anchor is None:
            assert observed["baseline"] == observed["neutral"] == observed["anchored"]
        called = {a: whole_splits(observed[a]["duplications"]) for a in ARMS}
        changed_d += called["neutral"] != called["anchored"]
        profile = observed["positive_anchor_profile"]
        if profile:
            margin = profile["log_odds_for_D_to_tie"]
            infeasible_d += margin is None
            if margin is not None:
                margins.append(margin)
        if anchor:
            a, b, label, p = anchor
            d = tuple(sorted((a, b))) in cross_pairs(observed["anchored"]["duplications"])
            expected = math.log(p if d == (label == "D") else 1 - p)
            assert abs(expected - observed["anchored"]["evidence_log_weight"]) < 1e-8
            neutral_d = tuple(sorted((a, b))) in cross_pairs(observed["neutral"]["duplications"])
            neutral_evidence = math.log(p if neutral_d == (label == "D") else 1 - p)
            assert observed["anchored"]["objective"] >= observed["neutral"]["objective"] + neutral_evidence - 1e-8
        per_arm = {}
        for arm in ARMS:
            pred = {pair for pair in cross_pairs(observed[arm]["duplications"]) if set(pair) <= allowed}
            tp = len(pred & heldout_true)
            counts[arm].update(heldout_tp=tp, heldout_calls=len(pred), heldout_positives=len(heldout_true),
                               exact_tp=len(called[arm] & whole_splits(case["truth"])),
                               exact_calls=len(called[arm]), exact_positives=len(case["truth"]),
                               transfers=int(observed[arm]["T2"]), x=int(observed[arm]["X"]))
            per_arm[arm] = (tp, len(pred))
        tables.append((*per_arm["neutral"], *per_arm["anchored"], len(heldout_true)))
    return {
        "scheduled": len(rows), "statuses": dict(statuses), "anchors": anchors,
        "changed_D_splits": changed_d, "counts": {a: dict(c) for a, c in counts.items()},
        "positive_anchor_infeasible": infeasible_d, "positive_anchor_finite": len(margins),
        "positive_anchor_median_log_odds_to_tie": median(margins) if margins else None,
        "positive_anchor_above_supplied_log_odds": sum(x > math.log(19.) + 1e-8 for x in margins),
        "paired_ci95": paired_intervals(tables) if tables else {},
        "median_probe_wall_s": median(r["wall_seconds"] for r in measured) if measured else None,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    cases = {c["family"]: c for c in json.loads((args.base / "manifest-final.json").read_text())["cases"]}
    prior = {r["family"]: r for r in load_rows(args.base / "probe.jsonl")}
    rows = load_rows(args.base / "probe-final.jsonl")
    assert len(rows) == len(prior) == len(cases)
    assert {r["family"] for r in rows} == cases.keys() == prior.keys()
    for row in rows:
        orig = prior[row["family"]]
        assert orig["status"] == row["status"]
        if row["status"] == "success":
            assert orig["output"] == {k: row["output"][k] for k in orig["output"]}
    scopes = {f"{group}_{mode}": [r for r in rows if (r["group"], r["mode"]) == (group, mode)]
              for group, mode in (("synthetic", "full"), ("synthetic", "masked"), ("yeast", "masked"))}
    scopes["synthetic_combined"] = [r for r in rows if r["group"] == "synthetic"]
    result = {key: summarize(group, cases) for key, group in scopes.items()}
    result["synthetic_anchor_correct"] = sum(c["anchor_correct"] for c in cases.values() if c["group"] == "synthetic")
    result["synthetic_fit_status"] = dict(Counter(r["status"] for r in load_rows(args.base / "fit.jsonl")))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
