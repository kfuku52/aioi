"""Test a neutral-flank transfer statistic under local JC69 rate variation."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import time


SEEDS = 256
SITES = 800
OUTGROUP = Fraction("0.12")
SPECIES = Fraction("0.04")
TRANSFER = Fraction("0.02")
DUPLICATION = Fraction("0.045")


def effective_lengths(age, terminal_rate=Fraction(1), stem_rate=Fraction(1)):
    return (OUTGROUP, (OUTGROUP - age) * stem_rate, age * terminal_rate)


def sequence_triplet(seed, lengths):
    rng = random.Random(seed)
    outgroup, stem, terminal = (0.75 * -math.expm1(-4 * float(length) / 3)
                                for length in lengths)

    def mutate(base, probability):
        if rng.random() < probability:
            return (base + rng.randrange(1, 4)) % 4
        return base

    states = [bytearray() for _ in range(3)]
    for _ in range(SITES):
        root = rng.randrange(4)
        ancestor = mutate(root, stem)
        states[0].append(mutate(ancestor, terminal))
        states[1].append(mutate(ancestor, terminal))
        states[2].append(mutate(root, outgroup))
    return tuple(bytes(tip) for tip in states)


def distance(a, b):
    differing = sum(x != y for x, y in zip(a, b, strict=True))
    proportion = differing / len(a)
    if proportion >= 0.75:
        return None
    return -0.75 * math.log1p(-4 * proportion / 3)


def normalized(triplet):
    donor, recipient, outgroup = triplet
    focal = distance(donor, recipient)
    one = distance(donor, outgroup)
    two = distance(recipient, outgroup)
    if focal is None or one is None or two is None or one + two == 0:
        return None
    return focal / (one + two)


def evaluate(seed, inside, outside):
    ratios = []
    digest = hashlib.sha256()
    for side in range(2):
        inner = sequence_triplet(4 * seed + 2 * side, inside)
        outer = sequence_triplet(4 * seed + 2 * side + 1, outside)
        for tips in (inner, outer):
            for sequence in tips:
                digest.update(sequence)
        first, second = normalized(inner), normalized(outer)
        ratios.append(None if first is None or second in (None, 0) else first / second)
    if None in ratios:
        status = "unscorable"
    else:
        status = "positive" if max(ratios) < 0.8 else "negative"
    return {"seed": seed, "ratios": ratios, "status": status, "sha256": digest.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    treatments = {
        "clock_transfer": effective_lengths(TRANSFER),
        "clock_duplication_loss": effective_lengths(DUPLICATION),
        "local_rates_duplication_loss": effective_lengths(
            DUPLICATION, TRANSFER / DUPLICATION, (OUTGROUP - TRANSFER) / (OUTGROUP - DUPLICATION)
        ),
    }
    assert treatments["clock_transfer"] == treatments["local_rates_duplication_loss"]
    background = effective_lengths(SPECIES)
    start = time.monotonic()
    rows = {}
    for arm, inside in treatments.items():
        rows[arm] = []
        for seed in range(SEEDS):
            row = (evaluate(seed, inside, background) if time.monotonic() - start <= 180
                   else {"seed": seed, "status": "timeout"})
            rows[arm].append(row)
    equality = sum(a.get("sha256") is not None and a["sha256"] == b.get("sha256") for a, b in
                   zip(rows["clock_transfer"], rows["local_rates_duplication_loss"], strict=True))
    totals = {arm: dict(Counter(row["status"] for row in values)) for arm, values in rows.items()}
    result = {"totals": totals, "equal_observations": equality,
              "lengths": {arm: list(map(str, lengths)) for arm, lengths in treatments.items()},
              "background_lengths": list(map(str, background)), "sites_per_window": SITES,
              "rows": rows, "wall_s": time.monotonic() - start}
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
    print(json.dumps({"totals": totals, "equal_observations": equality}, indent=2))


if __name__ == "__main__":
    main()
