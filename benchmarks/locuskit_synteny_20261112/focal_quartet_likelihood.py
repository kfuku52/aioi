"""Compare site counts and optimized quartet likelihood on paired focal sequences."""

import argparse
from collections import Counter
import gzip
from itertools import product
import json
import math
from pathlib import Path
import time

import numpy as np
from scipy.optimize import minimize

from focal_site_conflict import FAMILIES, PROFILES, calls, descendant, site_counts


SEED = 202611130041
TOPOLOGIES = ((0, 2, 1, 3), (0, 3, 1, 2), (0, 1, 2, 3))


def pattern_classes():
    representatives = {}
    index = []
    for pattern in product(range(4), repeat=4):
        labels = {state: i for i, state in enumerate(dict.fromkeys(pattern))}
        canonical = tuple(labels[state] for state in pattern)
        index.append(representatives.setdefault(canonical, len(representatives)))
    return np.array(list(representatives)).T, np.array(index)


PATTERNS, CLASS = pattern_classes()
MULTIPLICITY = np.bincount(CLASS)


def probabilities(lengths, order):
    decay = np.exp(-4 * lengths / 3)
    transitions = np.eye(4) - 0.25
    matrix = 0.25 + decay[:, None, None] * transitions
    derivative = (-4 / 3 * decay[:, None, None]) * transitions
    tips = PATTERNS[list(order)]
    a, b, c, d = (matrix[i][:, states] for i, states in enumerate(tips))
    da, db, dc, dd = (derivative[i][:, states] for i, states in enumerate(tips))
    left, right = a * b, c * d
    project_right = matrix[4] @ right
    project_left = matrix[4] @ left

    def marginal(x, y):
        return 0.25 * (x * y).sum(axis=0)

    values = marginal(left, project_right)
    jacobian = np.stack((marginal(da * b, project_right), marginal(a * db, project_right),
                         marginal(dc * d, project_left), marginal(c * dd, project_left),
                         marginal(left, derivative[4] @ right)))
    return values, jacobian


def fit(counts, order):
    def objective(lengths):
        values, jacobian = probabilities(lengths, order)
        return -counts @ np.log(values), -(jacobian @ (counts / values))

    trials = [minimize(objective, np.full(5, start), jac=True, method="L-BFGS-B",
                       bounds=[(1e-7, 8)] * 5, options={"ftol": 1e-10, "maxiter": 300})
              for start in (0.10, 0.50)]
    valid = [trial for trial in trials if trial.success and math.isfinite(trial.fun)]
    if not valid:
        return None
    return -min(trial.fun for trial in valid), len(valid)


def simulate(profile, internal, sites, mixture, rng):
    shape = FAMILIES, sites
    rate = rng.choice([0.25, 1.75], size=shape) if mixture else 1.0
    first = rng.integers(0, 4, size=shape)

    def evolve(ancestor, length):
        if not mixture:
            return descendant(ancestor, length, rng)
        chance = -0.75 * np.expm1(-4 * length * rate / 3)
        offsets = rng.integers(1, 4, size=shape)
        return (ancestor + offsets * (rng.random(shape) < chance)) % 4

    second = evolve(first, internal)
    return np.stack([evolve(ancestor, edge) for ancestor, edge in
                     zip((first, second, first, second), PROFILES[profile], strict=True)])


def evaluate(rng):
    rows = []
    for profile, internal, sites, mixture in product(PROFILES, (0.04, 0.16), (800, 3200), (False, True)):
        generated = simulate(profile, internal, sites, mixture, rng)
        # Swapping the two B sequences permutes the three already fitted hypotheses.
        for family in range(FAMILIES):
            sample = generated[:, family]
            codes = np.ravel_multi_index(sample, (4, 4, 4, 4))
            counts = np.bincount(CLASS[codes], minlength=PATTERNS.shape[1])
            fits = [fit(counts, topology) for topology in TOPOLOGIES]
            for swapped in (False, True):
                result = {"family": family, "profile": profile, "internal": internal, "sites": sites,
                          "mixture": mixture, "swapped": swapped}
                if any(fit_result is None for fit_result in fits):
                    rows.append(result | {"status": "optimizer_failed"})
                    continue
                ordering = (1, 0, 2) if swapped else (0, 1, 2)
                likelihoods, converged = zip(*(fits[index] for index in ordering), strict=True)
                pattern_counts = site_counts(sample[[0, 1, 3, 2]] if swapped else sample)
                _, baseline, _ = calls(*pattern_counts)
                concordant, crossed, same_species = likelihoods
                rows.append(result | {"status": "success", "likelihoods": likelihoods,
                                     "converged_starts": converged, "baseline": bool(baseline),
                                     "candidate": bool(crossed > same_species and crossed - concordant >= 2)})
    return rows


def verify():
    lengths = np.array([0.07, 0.23, 0.62, 0.12, 0.13])
    values, jacobian = probabilities(lengths, TOPOLOGIES[0])
    np.testing.assert_allclose(values @ MULTIPLICITY, 1, atol=1e-12)
    step = 1e-6
    for i, shift in enumerate(np.eye(5) * step):
        plus, _ = probabilities(lengths + shift, TOPOLOGIES[0])
        minus, _ = probabilities(lengths - shift, TOPOLOGIES[0])
        np.testing.assert_allclose(jacobian[i], (plus - minus) / (2 * step), atol=1e-9)
    # Compare the fitted values under the implied permutation with independent refits.
    sample = simulate("unequal", 0.16, 800, False, np.random.default_rng(121))[:, 0]
    counts = np.bincount(CLASS[np.ravel_multi_index(sample, (4, 4, 4, 4))], minlength=PATTERNS.shape[1])
    swapped = np.bincount(CLASS[np.ravel_multi_index(sample[[0, 1, 3, 2]], (4, 4, 4, 4))],
                          minlength=PATTERNS.shape[1])
    original_fits = [fit(counts, order)[0] for order in TOPOLOGIES]
    swapped_fits = [fit(swapped, order)[0] for order in TOPOLOGIES]
    np.testing.assert_allclose(swapped_fits, np.array(original_fits)[[1, 0, 2]], atol=1e-5, rtol=0)


def summarize(rows):
    settings = {}
    for row in rows:
        key = tuple(row[field] for field in ("profile", "internal", "sites", "mixture", "swapped"))
        item = settings.setdefault(key, Counter())
        item[row["status"]] += 1
        if row["status"] == "success":
            item["baseline_calls"] += row["baseline"]
            item["candidate_calls"] += row["candidate"]
    names = ("profile", "internal", "sites", "mixture", "swapped")
    return [dict(zip(names, key, strict=True)) | dict(values) for key, values in settings.items()]


def expected_likelihoods():
    rows = []
    lengths = np.array([PROFILES["unequal"][index] for index in TOPOLOGIES[0]] + [0.0])
    for internal, mixture in product((0.04, 0.16), (False, True)):
        lengths[-1] = internal
        rates = (0.25, 1.75) if mixture else (1.0,)
        values = np.mean([probabilities(lengths * rate, TOPOLOGIES[0])[0] for rate in rates], axis=0)
        weights = values * MULTIPLICITY
        np.testing.assert_allclose(weights.sum(), 1, atol=1e-12)
        fitted = [fit(weights, order) for order in TOPOLOGIES]
        if any(value is None for value in fitted):
            raise ValueError("Expected site-pattern optimization failed")
        rows.append({"internal": internal, "mixture": mixture,
                     "expected_log_likelihood_per_site": [value[0] for value in fitted]})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    verify()
    rows = evaluate(np.random.default_rng(SEED))
    settings = summarize(rows)
    if len(rows) != 3840 or time.monotonic() - start > 180:
        raise ValueError("Unexpected inventory or budget")
    gate = all(row.get("success") == FAMILIES and (row["candidate_calls"] >= 96 if row["swapped"]
               else row["candidate_calls"] <= 6) for row in settings)
    report = {"seed": SEED, "gate_passed": gate, "statuses": dict(Counter(row["status"] for row in rows)),
              "settings": settings, "rows": rows, "expected_likelihoods_posthoc": expected_likelihoods()}
    args.output.write_bytes(gzip.compress((json.dumps(report, sort_keys=True) + "\n").encode(), mtime=0))
    for row in settings:
        print(row)
    print("gate_passed", gate)


if __name__ == "__main__":
    main()
