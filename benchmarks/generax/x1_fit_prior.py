"""Fit family-level mixture weights from independent training OG run documents."""
import argparse
import json
import math
from pathlib import Path


def design(report):
    if report["status"] != "ok":
        raise ValueError("Expected feasible X evidence")
    return {
        "background": report["background"],
        "components": [{k: v for k, v in c.items() if k not in {"posterior", "log_evidence"}}
                       for c in report["components"]],
    }


def train(reports, strength=2.):
    """MAP EM with a Dirichlet(1 + strength * initial weights) prior."""
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("Strength must be finite and positive")
    first = next(iter(reports), None)
    if first is None:
        raise ValueError("No training families")
    prior = design(first)
    start = [c["weight"] for c in prior["components"]]
    if not all(w > 0 for w in start) or not math.isclose(sum(start), 1, abs_tol=1e-8):
        raise ValueError("Invalid starting prior")
    rows = []
    for r in reports:
        if design(r) != prior:
            raise ValueError("Cannot pool different X priors")
        z = [c["log_evidence"] for c in r["components"]]
        peak = max(v for v in z if v is not None)
        if not math.isfinite(peak):
            raise ValueError("Nonfinite evidence")
        rows.append([0 if v is None else math.exp(v-peak) for v in z])
    w = start.copy()
    for _ in range(20000):
        sums = [strength * v for v in start]
        for likelihood in rows:
            t = [p*q for p, q in zip(w, likelihood)]
            total = sum(t)
            for j, x in enumerate(t):
                sums[j] += x/total
        updated = [x/sum(sums) for x in sums]
        delta = max(abs(a-b) for a, b in zip(updated, w))
        w = updated
        if delta < 1e-10:
            break
    else:
        raise ValueError("Mixture EM did not converge")
    for c, v in zip(prior["components"], w):
        c["weight"] = v
    return prior


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--strength", type=float, default=2.)
    args = p.parse_args()
    reports = []
    seen = set()
    for path in args.runs:
        run = json.loads(path.read_text())
        if run["exit_code"] != 0:
            raise ValueError(f"Incomplete fit: {path}")
        key = path.resolve()
        if key in seen:
            raise ValueError(f"Duplicate training file: {path}")
        seen.add(key)
        reports.append(run["x1_posterior"])
    out = train(reports, args.strength)
    with args.output.open("x") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
