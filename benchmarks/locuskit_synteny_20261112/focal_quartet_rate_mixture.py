"""Estimate two site-rate classes independently for each focal quartet topology."""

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

from focal_quartet_likelihood import CLASS, MULTIPLICITY, PATTERNS, TOPOLOGIES, fit, probabilities
from focal_site_conflict import FAMILIES, PROFILES


SEED = 202611130042
GENERATORS = ("constant", "two_rates", "gamma")


def mixture(params, order):
    lengths, delta = params[:5], params[5]
    slow, fast = 1 - delta, 1 + delta
    low, low_jacobian = probabilities(lengths * slow, order)
    high, high_jacobian = probabilities(lengths * fast, order)
    gradient = np.vstack((slow * low_jacobian + fast * high_jacobian,
                          lengths @ (high_jacobian - low_jacobian)))
    return (low + high) / 2, gradient / 2


def fit_mixture(counts, order, constant):
    def objective(params):
        values, jacobian = mixture(params, order)
        return -counts @ np.log(values), -(jacobian @ (counts / values))

    trials = [minimize(objective, np.array([length] * 5 + [delta]), jac=True, method="L-BFGS-B",
                       bounds=[(1e-7, 8)] * 5 + [(0.0, 0.98)],
                       options={"ftol": 1e-10, "maxiter": 300})
              for length, delta in ((0.10, 0.25), (0.50, 0.75))]
    valid = [trial for trial in trials if trial.success and math.isfinite(trial.fun)]
    if not valid:
        return None
    best = min(valid, key=lambda trial: trial.fun)
    if -best.fun < constant:
        return constant, 0.0, len(valid), True
    return -best.fun, float(best.x[5]), len(valid), False


def simulate(profile, internal, sites, generator, rng):
    shape = FAMILIES, sites
    if generator == "constant":
        rate = 1.0
    elif generator == "two_rates":
        rate = rng.choice((0.25, 1.75), size=shape)
    else:
        rate = rng.gamma(0.6, 1 / 0.6, size=shape)
    first = rng.integers(0, 4, size=shape)

    def evolve(ancestor, length):
        chance = -0.75 * np.expm1(-4 * length * rate / 3)
        offset = rng.integers(1, 4, size=shape)
        return (ancestor + offset * (rng.random(shape) < chance)) % 4

    second = evolve(first, internal)
    return np.stack([evolve(ancestor, edge) for ancestor, edge in
                     zip((first, second, first, second), PROFILES[profile], strict=True)])


def conflict(values):
    return bool(values[1] > values[2] and values[1] - values[0] >= 2)


def evaluate(rng):
    rows = []
    settings = []
    for profile, internal, sites, generator in product(PROFILES, (0.04, 0.16), (800, 3200), GENERATORS):
        generated = simulate(profile, internal, sites, generator, rng)
        settings_rows = []
        for family in range(FAMILIES):
            sample = generated[:, family]
            codes = np.ravel_multi_index(sample, (4,) * 4)
            counts = np.bincount(CLASS[codes], minlength=PATTERNS.shape[1])
            constants = [fit(counts, order) for order in TOPOLOGIES]
            mixtures = [fit_mixture(counts, order, constant[0]) if constant is not None else None
                        for order, constant in zip(TOPOLOGIES, constants, strict=True)]
            for swapped in (False, True):
                row = {"profile": profile, "internal": internal, "sites": sites, "generator": generator,
                       "family": family, "swapped": swapped}
                if any(result is None for result in mixtures):
                    settings_rows.append(row | {"status": "optimizer_failed"})
                    continue
                indices = (1, 0, 2) if swapped else (0, 1, 2)
                baseline = [constants[i][0] for i in indices]
                values, deltas, starts, nested = zip(*(mixtures[i] for i in indices), strict=True)
                settings_rows.append(row | {
                    "status": "success", "baseline": conflict(baseline), "candidate": conflict(values),
                    "baseline_likelihoods": baseline, "mixture_likelihoods": values,
                    "deltas": deltas, "converged_starts": starts, "nested_selected": nested,
                })
        rows.extend(settings_rows)
        for swapped in (False, True):
            arm = [row for row in settings_rows if row["swapped"] == swapped]
            success = [row for row in arm if row["status"] == "success"]
            settings.append({"profile": profile, "internal": internal, "sites": sites,
                             "generator": generator, "swapped": swapped, "success": len(success),
                             "baseline_calls": sum(row["baseline"] for row in success),
                             "candidate_calls": sum(row["candidate"] for row in success)})
    return rows, settings


def verify():
    params = np.array([0.07, 0.23, 0.62, 0.12, 0.13, 0.65])
    order = TOPOLOGIES[0]
    values, jacobian = mixture(params, order)
    np.testing.assert_allclose(values @ MULTIPLICITY, 1, atol=1e-12)
    step = 1e-6
    for index, shift in enumerate(np.eye(6) * step):
        plus, _ = mixture(params + shift, order)
        minus, _ = mixture(params - shift, order)
        np.testing.assert_allclose(jacobian[index], (plus - minus) / (2 * step), atol=1e-9)
    constant, _ = mixture(np.r_[params[:5], 0.0], order)
    np.testing.assert_array_equal(constant, probabilities(params[:5], order)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    verify()
    rows, settings = evaluate(np.random.default_rng(SEED))
    if len(rows) != 5760 or time.monotonic() - start > 180:
        raise ValueError("Unexpected inventory or budget")
    gate = all(row["success"] == 120 and (row["candidate_calls"] >= 96 if row["swapped"]
               else row["candidate_calls"] <= 6) for row in settings)
    report = {"seed": SEED, "gate_passed": gate, "statuses": dict(Counter(row["status"] for row in rows)),
              "settings": settings, "rows": rows}
    args.output.write_bytes(gzip.compress((json.dumps(report, sort_keys=True) + "\n").encode(), mtime=0))
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}))


if __name__ == "__main__":
    main()
