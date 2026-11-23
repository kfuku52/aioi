"""Paired accuracy summaries. Bootstrap families within generating regime."""

import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np
from common import counts


def read(path):
    with gzip.open(path, "rt") as f:
        rows = [json.loads(line) for line in f]
    assert len(rows) == len({r["case"]["family"] for r in rows})
    return rows


def ratio(c):
    a, b, d = c
    return (2 * a / (2 * a + b + d)) if 2 * a + b + d else 0.0


def eligible(rows, *arms):
    return [
        r
        for r in rows
        if all(r["runs"].get(k, {}).get("status") == "success" for k in arms)
    ]


def calls(r, arm, t):
    return [e for e, p in r["runs"]["rates"][arm] if p >= t]


def rate_metrics(rows, arm, t):
    c = np.zeros(3, dtype=int)
    fp = neg = 0
    for r in rows:
        predicted = calls(r, arm, t)
        c += counts(Counter(r["case"]["truth"]["T2"]), Counter(predicted))
        if r["case"]["cohort"] == "DL":
            neg += 1
            fp += bool(predicted)
    return {
        "F1": ratio(c),
        "counts": c.tolist(),
        "fpr": fp / neg if neg else None,
        "false_families": fp,
        "negatives": neg,
    }


def calibrate(rows):
    dev = eligible(rows, "rates", "ordinary")
    result = {}
    for arm in ("plugin", "mixture"):
        thresholds = {1.00001} | {
            p for r in dev for _, p in r["runs"]["rates"][arm] if p > 0
        }
        valid = [(t, rate_metrics(dev, arm, t)) for t in thresholds]
        t, s = max(
            ((t, s) for t, s in valid if s["fpr"] <= 0.1),
            key=lambda x: (x[1]["F1"], x[0]),
        )
        result[arm] = dict(threshold=t, **s)
    return result


def obs(r, k, lock):
    if k in ("max", "expected"):
        return r["runs"]["pool"][k]
    if k in ("plugin", "mixture"):
        p = calls(r, k, lock[k]["threshold"])
        return {
            "T2": counts(Counter(r["case"]["truth"]["T2"]), Counter(p)),
            "positive": bool(p),
        }
    return r["runs"][k]


def lookup(k):
    return {
        "max": "pool",
        "expected": "pool",
        "plugin": "rates",
        "mixture": "rates",
    }.get(k, k)


def aggregate(x, metric):
    if metric in ("D", "copy", "T2"):
        a, b, c = x.T
        return np.divide(
            2 * a,
            2 * a + b + c,
            out=np.zeros_like(a, dtype=float),
            where=(2 * a + b + c) > 0,
        )
    return x


def paired(rows, a, b, metric, lock=None):
    rows = eligible(rows, lookup(a), lookup(b))
    if not rows:
        return {}
    x, y = (
        np.asarray([obs(r, k, lock)[metric] for r in rows], dtype=float) for k in (a, b)
    )
    if x.ndim == 1:
        x = x[:, None]
        y = y[:, None]
    groups = {}
    for i, r in enumerate(rows):
        case = r["case"]
        groups.setdefault(
            (case.get("regime", case.get("cohort", "yeast")), case.get("pillar", i)), []
        ).append(i)
    strata = {}
    for (s, _), idx in groups.items():
        strata.setdefault(s, []).append(idx)
    sampled = []
    rng = np.random.default_rng(91903)
    for v in strata.values():
        a1 = np.array(v)
        sampled.append(a1[rng.integers(len(v), size=(5000, len(v)))].reshape(5000, -1))
    idx = np.concatenate(sampled, axis=1)

    def estimates(x, idx):
        return aggregate(x[idx].mean(axis=1), metric).reshape(-1)

    ar = np.arange(len(x))[None, :]
    ex, ey = estimates(x, ar)[0], estimates(y, ar)[0]
    ci = np.quantile(estimates(x, idx) - estimates(y, idx), [0.025, 0.975])
    return {
        "n": len(rows),
        "clusters": len(groups),
        "a": ex,
        "b": ey,
        "diff": ex - ey,
        "ci": ci.tolist(),
    }


def design_decisions(root):
    rows = read(root / "dev.jsonl.gz")
    cod = read(root / "coding-dev.jsonl.gz")
    yeast = read(root / "yeast.jsonl.gz")
    lock = calibrate(rows)
    out = {"rates": lock, "paired": {}}
    for k, z, a, b, m in [
        ("A1", rows, "race", "ordinary", "D"),
        ("A2", rows, "race", "double", "D"),
        ("A3", yeast, "race", "ordinary", "copy"),
        ("A4", yeast, "race", "double", "copy"),
        ("B1", rows, "expected", "ordinary", "rf"),
        ("B2", rows, "expected", "max", "rf"),
        ("C", rows, "mixture", "plugin", "T2"),
        (
            "D1",
            [r for r in cod if r["case"]["regime"] == "hetero"],
            "partition",
            "pooled",
            "rf",
        ),
        (
            "D2",
            [r for r in cod if r["case"]["regime"] == "equal"],
            "partition",
            "pooled",
            "rf",
        ),
    ]:
        out["paired"][k] = paired(z, a, b, m, lock)
    return out


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    info = design_decisions(root)
    (root / "development-decision.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))
