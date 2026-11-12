"""Compute required local rate bounds and conditional finite-site power."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import time


SPLIT = Fraction("0.04")
OUTGROUP_SPLIT = Fraction("0.12")
TERMINAL_LENGTH = Fraction("0.02")
OUTGROUP_LENGTH = Fraction("0.12")
STEM_LENGTH = Fraction("0.10")
ALPHA = 0.05
MIN_POWER = 0.50


def mismatch(distance):
    return -0.75 * math.expm1(-4 * float(distance) / 3)


def binomial_masses(sites, probability):
    """Binomial masses in order, accumulating in log space to reach the mode."""
    log_mass = sites * math.log1p(-probability)
    log_odds = math.log(probability) - math.log1p(-probability)
    for mismatches in range(sites + 1):
        yield math.exp(log_mass)
        if mismatches < sites:
            log_mass += math.log((sites - mismatches) / (mismatches + 1)) + log_odds


def power(sites, null, alternative):
    total_null = total_alternative = 0.0
    cutoff = -1
    for mismatches, (mass_null, mass_alternative) in enumerate(zip(
            binomial_masses(sites, null), binomial_masses(sites, alternative), strict=True)):
        if total_null + mass_null > ALPHA:
            break
        cutoff = mismatches
        total_null += mass_null
        total_alternative += mass_alternative
    return {"cutoff_per_side": cutoff, "one_side_false_positive": total_null,
            "one_side_recall": total_alternative, "both_sides_false_positive": total_null**2,
            "both_sides_recall": total_alternative**2,
            "passed": total_alternative**2 >= MIN_POWER and total_null**2 <= ALPHA}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    thresholds = {
        "terminal_rate_lower_bound_must_exceed": TERMINAL_LENGTH / SPLIT,
        "unresolved_outgroup_and_stem_rate_upper_bound_must_be_below":
            (OUTGROUP_LENGTH + STEM_LENGTH) / (2 * OUTGROUP_SPLIT - SPLIT),
        "stem_rate_upper_bound_if_outgroup_length_is_known_must_be_below":
            STEM_LENGTH / (OUTGROUP_SPLIT - SPLIT),
    }
    alternative = mismatch(2 * TERMINAL_LENGTH)
    rows = []
    for rate in ("0.50", "0.65", "0.75", "0.90"):
        null = mismatch(2 * SPLIT * Fraction(rate))
        for sites in (200, 800, 3200, 12800):
            if time.monotonic() - start > 180:
                rows.append({"rate": rate, "sites": sites, "status": "timeout"})
                continue
            row = power(sites, null, alternative)
            assert row["one_side_false_positive"] <= ALPHA
            if null == alternative:
                assert row["both_sides_false_positive"] == row["both_sides_recall"]
            rows.append({"rate": rate, "sites": sites, "null_mismatch": null,
                         "alternative_mismatch": alternative, "status": "success", **row})
    result = {"rate_thresholds": {key: str(value) for key, value in thresholds.items()},
              "rows": rows, "wall_s": time.monotonic() - start}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["rate_thresholds"], indent=2))
    for row in rows:
        print(row["rate"], row["sites"], row["status"],
              round(row.get("both_sides_recall", 0), 6), row.get("passed"))


if __name__ == "__main__":
    main()
