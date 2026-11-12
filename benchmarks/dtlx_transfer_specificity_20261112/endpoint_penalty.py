"""Measure how well the fixed-state likelihood cost ranks true T2 gains."""
import gzip
import json

import numpy as np

from endpoint_screen import VALIDATION, crossed_arms, gz_json, select
from run import matched_counts, t_signature


def development():
    truth = {case["family"]: case["truth"]["T2"] for case in
             gz_json(VALIDATION / "dtlx-transfer-specificity-20261112/manifest.json.gz")}
    arms = crossed_arms(VALIDATION / "dtlx-transfer-specificity-crossed-20261112/rows.jsonl.gz")
    rows = []
    for family, alternatives in sorted(arms.items()):
        original = alternatives["fitted"]
        alternate, choice = select(alternatives)
        if choice != "zero_used":
            continue
        expected = list(map(t_signature, truth[family]))
        before = matched_counts(expected, list(map(t_signature, original["T2"])))
        after = matched_counts(expected, list(map(t_signature, alternate["T2"])))
        rows.append({
            "family": family, "cohort": original["cohort"], "T2_true_count_change": after[0] - before[0],
            "objective_change": alternate["scores"]["objective_value"] - original["scores"]["objective_value"],
        })
    return rows


def confirmation():
    archive = VALIDATION / "dtlx-eta-endpoint-confirmation-20261112/endpoint-rows.jsonl.gz"
    rows = [json.loads(line) for line in gzip.decompress(archive.read_bytes()).splitlines()]
    return [
        {"family": row["family"], "cohort": row["cohort"],
         "T2_true_count_change": row["alternate_T2"][0] - row["baseline_T2"][0],
         "objective_change": row["objective_change"]}
        for row in rows if row["cohort"] in ("DTL", "DTLX") and row.get("choice") == "zero_used"
    ]


def summarize(rows):
    gain = np.asarray([r["objective_change"] for r in rows if r["T2_true_count_change"] > 0])
    other = np.asarray([r["objective_change"] for r in rows if r["T2_true_count_change"] <= 0])
    if not len(gain) or not len(other):
        raise ValueError("AUC requires both gain and no-gain families")
    # Scores are alternate minus fitted, so the smaller likelihood cost ranks higher.
    difference = gain[:, None] - other[None, :]
    pair_scores = (difference > 0) + .5 * (difference == 0)
    rng = np.random.default_rng(5111226)
    left = rng.integers(len(gain), size=(10000, len(gain)))
    right = rng.integers(len(other), size=(10000, len(other)))
    boot = pair_scores[left[:, :, None], right[:, None, :]].mean(axis=(1, 2))
    return {
        "gain_families": len(gain), "other_families": len(other),
        "median_objective_change_gain": float(np.median(gain)),
        "median_objective_change_other": float(np.median(other)),
        "AUC": float(pair_scores.mean()), "bootstrap_95_percent_interval": np.quantile(boot, [.025, .975]).tolist(),
        "families": rows,
    }


if __name__ == "__main__":
    print(json.dumps({"development": summarize(development()), "confirmation": summarize(confirmation())}, indent=2))
