"""Independent X1 forward enumeration with scope and copy-size specific rates."""
import argparse
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import conversion_tree as sim
from x1_beta_check import prior

EXAMPLES = Path(__file__).resolve().parents[2] / "examples/x1"


def parents(tree):
    if isinstance(tree, str):
        return set()
    return ({sim.leaves(tree)} if len(sim.leaves(tree)) >= 3 else set()).union(
        parents(tree[0]), parents(tree[1]))


def rates(scope, mapping, components):
    species = {mapping[sim.TIPS.index(g)] for g in scope}
    values = []
    for c in components:
        q = c["within" if len(species) == 1 else "mixed"]
        odds_multiplier = math.exp(c["slope"] * math.log2(len(scope) / 4))
        values.append(q * odds_multiplier / (1 - q + q * odds_multiplier))
    return np.array(values)


def enumerate_model(cat, mapping, spec):
    index = {sim.ROOTS[i]: k for k, group in enumerate(sim.GROUPS) for i in group}
    cs = spec["components"]
    weights = np.array([c["weight"] for c in cs])
    hist = np.zeros((105, 3))
    mass = np.zeros((105, len(cs)))
    calls = [Counter() for _ in range(105)]
    for i, tree in enumerate(sim.ROOTS):
        if spec["background"] == "beta":
            base = np.array([prior(tree, c["beta"]) for c in cs])
        else:
            base = math.exp(cat[i]["base"])
        eta = {p: rates(p, mapping, cs) for p in parents(tree)}
        total = np.zeros(len(cs))
        for u, blocks, m, coefficient in sim.histories(tree):
            j = index[u]
            consumed = {b[1] for b in blocks}
            rotated = {b[0] for b in blocks}
            assert len(eta.keys() - consumed - rotated) == m
            w = np.full(len(cs), coefficient)
            for p in sorted(eta):
                q = eta[p]
                if p not in consumed:
                    w *= q if p in rotated else 1-q
            total += w
            mass[j] += base*w
            weighted = np.dot(weights, base*w)
            hist[j, len(blocks)] += weighted
            for b in blocks:
                calls[j][b] += weighted
        assert np.max(abs(total - 1)) < 1e-11
    return mass, hist, calls


def check(exe, catalog, mapping, bg):
    cat = json.loads((catalog / (mapping + ".json")).read_text())
    path = EXAMPLES / (bg + ".json")
    spec = json.loads(path.read_text())
    mass, hist, calls = enumerate_model(cat, mapping, spec)
    total = hist.sum(axis=1)

    def trial(j):
        n = 8192 if j % 13 == 0 else 0
        errors = []
        for k in (0, -1):
            x = sim.native(exe, mapping, sim.GROUPS[j][k], None,
                           extra=["--x-posterior", str(path), "--x-draws", str(n)])
            v = x["x1_posterior"]
            assert abs(v["log_evidence"] - math.log(total[j])) < 1e-8
            assert abs(v["probability_any_X"] - (1 - hist[j, 0]/total[j])) < 1e-8
            assert abs(v["expected_X"] - hist[j] @ np.arange(3)/total[j]) < 1e-8
            for q, c in enumerate(v["components"]):
                assert abs(c["log_evidence"] - math.log(mass[j, q])) < 1e-8
                assert abs(c["posterior"] - c["weight"] * mass[j, q] / total[j]) < 1e-8
            if not n:
                assert v["sample"] is None
                continue
            observed = np.zeros(3)
            s = v["sample"]
            for r in s["histogram"]:
                observed[r["count"]] = r["draws"]
            assert observed.sum() == n
            errors.append(max(abs(observed/n - hist[j]/total[j])))
            found = {tuple("".join(t) for t in r["feature"][1:]): r["support"] for r in s["calls"]}
            for b, p in calls[j].items():
                if p/total[j] > .39:
                    assert b in found
            for b, p in found.items():
                errors.append(abs(calls[j][b]/total[j]-p))
        return max(errors, default=0.)

    with ThreadPoolExecutor(4) as pool:
        worst = max(pool.map(trial, range(105)))
    print(mapping, bg, "210 exact checks, max MC error", worst, flush=True)
    assert worst < .04


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--catalog", type=Path, required=True)
    a = p.parse_args()
    for m in sim.CFG["mappings"]:
        check(a.aioi.resolve(), a.catalog, m, "dtl")
    check(a.aioi.resolve(), a.catalog, "AAAAAA", "beta")
