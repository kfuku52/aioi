"""Measure sequence evidence against a fixed syntenic copy pairing on JC69 quartets."""

import argparse
from collections import Counter
import gzip
from itertools import product
import json
import math
from pathlib import Path
import time

import numpy as np
from scipy.stats import binom


SEED = 202611130040
FAMILIES = 120
PROFILES = {"balanced": (0.08,) * 4, "unequal": (0.02, 0.90, 0.90, 0.02)}
EXCHANGE = {"none": 0, "first_quarter": 0.25, "whole": 1}


def descendant(state, distance, rng):
    change = -0.75 * math.expm1(-4 * distance / 3)
    offsets = rng.integers(1, 4, size=state.shape)
    return (state + offsets * (rng.random(state.shape) < change)) % 4


def quartet_sample(sites, internal, terminals, rng):
    copy_zero = rng.integers(0, 4, size=(FAMILIES, sites))
    copy_one = descendant(copy_zero, internal, rng)
    return np.stack([descendant(ancestor, length, rng) for ancestor, length in
                     zip((copy_zero, copy_one, copy_zero, copy_one), terminals, strict=True)])


def site_counts(focals):
    a0, a1, b0, b1 = focals
    return tuple(np.count_nonzero(mask, axis=-1) for mask in (
        (a0 == b0) & (a1 == b1) & (a0 != a1),
        (a0 == b1) & (a1 == b0) & (a0 != a1),
        (a0 == a1) & (b0 == b1) & (a0 != b0),
    ))


def calls(synteny, exchange, species):
    majority = (exchange > synteny) & (exchange > species)
    pvalues = binom.sf(exchange - 1, exchange + synteny, 0.5)
    return majority, majority & (pvalues <= 0.05), pvalues


def expected_splits(internal, terminals, fraction):
    def transition(source, dest, length):
        decay = math.exp(-4 * length / 3)
        return (1 - decay) / 4 + (decay if source == dest else 0)

    totals = np.zeros(3)
    for states in product(range(4), repeat=4):
        a0, a1, b0, b1 = states
        if a0 == b0 and a1 == b1 and a0 != a1:
            split = 0
        elif a0 == b1 and a1 == b0 and a0 != a1:
            split = 1
        elif a0 == a1 and b0 == b1 and a0 != b0:
            split = 2
        else:
            continue
        for ancestor, other in product(range(4), repeat=2):
            edges = zip((ancestor, other, ancestor, other), states, terminals, strict=True)
            totals[split] += (0.25 * transition(ancestor, other, internal) *
                              math.prod(transition(source, dest, length) for source, dest, length in edges))
    flipped = totals[[1, 0, 2]]
    return ((1 - fraction) * totals + fraction * flipped).tolist()


def evaluate(rng):
    rows, settings = [], []
    for profile, internal, sites in product(PROFILES, (0.04, 0.16), (200, 800, 3200)):
        focals = quartet_sample(sites, internal, PROFILES[profile], rng)
        for mode, fraction in EXCHANGE.items():
            simulated = focals.copy()
            swapped = int(sites * fraction)
            simulated[[2, 3], :, :swapped] = focals[[3, 2], :, :swapped]
            concordant, exchanged, species = site_counts(simulated)
            majority, candidate, pvalues = calls(concordant, exchanged, species)
            settings.append({"profile": profile, "internal": internal, "sites": sites, "exchange": mode,
                             "families": FAMILIES, "majority": int(majority.sum()),
                             "candidate": int(candidate.sum()),
                             "expected_site_probabilities": expected_splits(internal, PROFILES[profile], fraction),
                             "observed_site_fractions": [float(x.sum() / (FAMILIES * sites))
                                                         for x in (concordant, exchanged, species)]})
            rows.extend({"family_index": index, "profile": profile, "internal": internal, "sites": sites,
                         "exchange": mode, "status": "success", "majority": bool(majority[index]),
                         "candidate": bool(candidate[index]), "p": float(pvalues[index]),
                         "site_counts": [int(x[index]) for x in (concordant, exchanged, species)]}
                        for index in range(FAMILIES))
    return rows, settings


def verify():
    counts = site_counts(np.array([[0, 0, 0, 0], [1, 1, 0, 1], [0, 1, 1, 2], [1, 0, 1, 3]]))
    if tuple(counts) != (1, 1, 1):
        raise ValueError("Unexpected count for three splits and one four-state site")
    majority, candidate, p = calls(np.array([0, 1, 3]), np.array([0, 8, 4]), np.array([0, 1, 5]))
    if majority.tolist() != [False, True, False] or candidate.tolist() != [False, True, False]:
        raise ValueError("Unexpected no-call, exchange, or third-split behavior")
    for sample, observed, probability in zip((0, 9, 7), (0, 8, 4), p, strict=True):
        direct = math.fsum(math.comb(sample, count) * 0.5**sample for count in range(observed, sample + 1))
        if not math.isclose(direct, probability, abs_tol=1e-12):
            raise ValueError("Unexpected binomial tail")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    verify()
    rows, settings = evaluate(np.random.default_rng(SEED))
    if len(rows) != 4320 or time.monotonic() - start > 180:
        raise ValueError("Unexpected family inventory or budget")
    gate = all(row["candidate"] <= 0.05 * FAMILIES if row["exchange"] == "none"
               else row["candidate"] >= 0.80 * FAMILIES for row in settings
               if row["sites"] >= 800 and row["exchange"] in {"none", "whole"})
    report = {"seed": SEED, "gate_passed": gate, "statuses": dict(Counter(row["status"] for row in rows)),
              "settings": settings, "rows": rows}
    args.output.write_bytes(gzip.compress((json.dumps(report, sort_keys=True) + "\n").encode(), mtime=0))
    for row in settings:
        if row["sites"] >= 800:
            print(*(row[key] for key in ("profile", "internal", "sites", "exchange", "majority", "candidate")))
    print("gate_passed", gate)


if __name__ == "__main__":
    main()
