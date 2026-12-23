"""Exhaustive six-copy check with explicit convolution of split weights."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import math
from functools import cache
from pathlib import Path

import numpy as np
import conversion_tree as sim
from copy_background import NAMES, draw, probability


@cache
def split(n, beta):
    w = [0] + [math.gamma(i + beta + 1) / math.factorial(i) for i in range(1, n)]
    z = sum(w[i] * w[n - i] for i in range(1, n))
    return [0] + [2*w[i]*w[n-i]/z/math.comb(n, i) for i in range(1, n)]


def prior(t, beta):
    if isinstance(t, str):
        return 1.
    n = len(sim.leaves(t))
    return split(n, beta)[len(sim.leaves(t[0]))] * math.prod(prior(c, beta) for c in t)


def verify(exe):
    groups = {sim.ROOTS[i]: k for k, g in enumerate(sim.GROUPS) for i in g}
    betas = [-1.95, -1.5, -1., -.5, 0., 1., 3.]
    rates = np.array([0, .05, .1, .2, .4, .6, .8, 1.])
    mass = np.zeros((len(sim.GROUPS), len(betas), len(rates)))
    for t in sim.ROOTS:
        p = np.array([prior(t, b) for b in betas])
        for b, name in zip([-1.5, -1., 0.], NAMES):
            assert abs(p[betas.index(b)] - probability(t, name)) < 1e-12
        for u, blocks, m, c in sim.histories(t):
            mass[groups[u]] += p[:, None] * c * rates**len(blocks) * (1-rates)**m
    assert np.max(abs(mass.sum(axis=0)-1)) < 1e-11
    for j, g in enumerate(sim.GROUPS):
        for i in [g[0], g[-1]]:
            v = sim.native(exe, "AAAAAA", i, None, extra=["--x-root-mixture", "beta"])["x1_beta_profile"]
            z = np.log(mass[j])
            for point in v["surface"]:
                a = betas.index(point["beta"])
                b = list(rates).index(point["eta"])
                assert abs(point["log_probability"] - z[a, b]) < 1e-9
            assert v["log_best"] >= z.max()-1e-9
            assert v["log_no_x"] >= z[:, 0].max()-1e-9
            assert v["gain_over_no_x"] >= 0
    print("945 latent trees, 105 observed topologies, 2 rootings, 56 points passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", type=Path, required=True)
    exe = p.parse_args().aioi.resolve()
    verify(exe)
    with ThreadPoolExecutor(4) as pool:
        for k, name in enumerate(NAMES):
            for eta in (0., .4):
                tasks = [(k, eta, i) for i in range(100)]
                results = list(pool.map(lambda t: draw(exe, t, "beta"), tasks))
                print(name, eta, np.mean([v["eta"] for v in results]),
                      sum(v["gain_over_no_x"] > 2 for v in results))
