"""Verify tiny native probabilities with a high-precision positive exponential."""

import argparse
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path


def transition(q, n, t):
    scale = max(-q[i * n + i] for i in range(n))
    mean = scale * t
    identity = [Decimal(i == j) for i in range(n) for j in range(n)]
    if not mean:
        return identity
    matrix = [(entry + scale * identity[i]) / scale for i, entry in enumerate(q)]
    weight = (-mean).exp()
    power = identity
    result = [weight * x for x in identity]
    for k in range(1, 65):
        power = [sum(power[i*n+p] * matrix[p*n+j] for p in range(n))
                 for i in range(n) for j in range(n)]
        weight *= mean / k
        result = [x + weight * y for x, y in zip(result, power, strict=True)]
    return result


def error(observed, expected):
    observed, expected = float(observed), float(expected)
    if not expected:
        return abs(observed)
    return abs(observed / expected - 1)


def check(rows, baseline):
    results = []
    for row in rows:
        t, n, q = row["t"], row["n"], row["q"]
        with localcontext() as ctx:
            ctx.prec = 65
            p = transition(q, n, t)
            relative = max(error(a, b) for a, b in zip(row["p"], p, strict=True))
            probability = sum(weight * transition(q, n, 2*t*rate)[1] for rate, weight in
                              zip(row["rates"], row["weights"], strict=True)) * row["freq_A"]
            target = float(probability.ln()) if probability and float(probability) else None
        name = row["model"]
        covered = t * max(row["rates"]) <= Decimal("1e-8")
        report = {"model": name, "t": float(t), "max_relative_transition_error": relative,
                  "covered_effective_distances": covered, "oracle_log_likelihood": target}
        for backend in ("beagle", "reference", "edge", "derivative_objective"):
            score = row[backend]
            deviation = None if target is None or score is None else abs(float(score) - target)
            report[backend + "_error"] = deviation
            # This effective-time region is fully covered by the new branch,
            # including every positive-rate category.
            if covered and target is not None:
                assert deviation is not None and deviation <= 2e-10, (name, str(t), backend, score, target)
        if t <= Decimal("1e-8"):
            assert relative <= 2e-13, (name, str(t), relative)
        if t == 0:
            assert all(row[key] is None for key in ("beagle", "reference", "edge", "derivative_objective"))
        if t == 0 or t > Decimal("1e-8"):
            assert row["p"] == baseline[(name, t)]["p"], (name, str(t), "Ordinary matrix changed")
        results.append(report)
    assert all(math.isfinite(row["max_relative_transition_error"]) for row in results)
    return results


def load(path):
    return [json.loads(line, parse_float=Decimal) for line in path.read_text().splitlines()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    original = {(r["model"], r["t"]): r for r in load(args.baseline)}
    results = check(load(args.candidate), original)
    args.output.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
