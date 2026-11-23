"""Exact fixed-root DTL node marginals via an inside/outside pass."""

import json
from collections import Counter
from itertools import product
from math import comb, log, prod

import numpy as np
from common import key
from scipy.special import logsumexp

# isort: split
from event_accuracy import species_clades
from event_counts import CountInside, shape, tips


def posterior(species, mapping, tree, rates):
    base = CountInside(species, mapping, rates)
    clades = species_clades(species)
    n = base.n
    t = np.zeros((n, n))
    for i, rec in enumerate(base.rec):
        if rec:
            t[i, rec] = base.pt[i] / len(rec)
    ci = np.array([i for i, c in enumerate(base.children) if c], dtype=int)
    left = np.array([base.children[i][0] for i in ci], dtype=int)
    right = np.array([base.children[i][1] for i in ci], dtype=int)
    close = np.linalg.solve(base.system, np.eye(n))

    def inside(g):
        if isinstance(g, str):
            v = np.zeros(n)
            i = base.leaves[mapping[g]]
            v[i] = base.ps[i] * base.rho[i]
            scale = 0
        else:
            a, x = inside(g[0])
            b, y = inside(g[1])
            ca, cb = (Counter(mapping[k] for k in tips(c)) for c in g)
            scale = (
                x
                + y
                - log(prod(comb(ca[k] + cb[k], ca[k]) for k in ca.keys() | cb.keys()))
            )
            v = 2 * base.pd * a * b + a * (t @ b) + b * (t @ a)
            v[ci] += base.ps[ci] * (a[left] * b[right] + a[right] * b[left])
        v = close @ v
        m = v.max()
        if m <= 0:
            raise ZeroDivisionError("zero likelihood")
        saved[g] = v / m
        return saved[g], scale + log(m)

    saved = {}
    events = {}
    root = shape(tree)
    v, scale = inside(root)
    ll = scale + log(base.q @ v) - np.log1p(-base.q @ base.e)

    def outside(g, above):
        if isinstance(g, str):
            return
        a, b = (saved[c] for c in g)
        w = above @ close
        wa = w * a
        wb = w * b
        ab = wa[:, None] * t * b[None, :]
        ba = wb[:, None] * t * a[None, :]
        cross = w[ci] * base.ps[ci]
        z = (
            ab.sum()
            + ba.sum()
            + np.sum(2 * w * base.pd * a * b)
            + cross @ (a[left] * b[right] + a[right] * b[left])
        )
        assert z > 0
        l, r = map(tips, g)
        for m, u, v in [(ab, l, r), (ba, r, l)]:
            for i, j in zip(*np.nonzero(m)):
                e = key((u, v, clades[i], clades[j]))
                events[e] = float(m[i, j] / z)
        for child, other, obs in [(g[0], b, wb), (g[1], a, wa)]:
            derivative = w * (2 * base.pd * other + t @ other) + obs @ t
            derivative[left] += cross * other[right]
            derivative[right] += cross * other[left]
            outside(child, derivative / derivative.max())

    outside(root, base.q)
    return float(ll), events


def top(events):
    best = {}
    for e, v in events.items():
        a, b, *_ = json.loads(e)
        s = key(sorted((a, b)))
        if s not in best or (v, e) > best[s]:
            best[s] = (v, e)
    return sorted((e, p) for p, e in best.values())


def marginalize(species, mapping, tree):
    draws = []
    for d, l, t in product((0.05, 0.5), (0.05, 0.5), (0.0, 0.03, 0.2)):
        rates = {"duplication": d, "loss": l, "transfer": t}
        try:
            ll, events = posterior(species, mapping, tree, rates)
        except ZeroDivisionError:
            continue
        except ValueError as ex:
            if "subcritical" in str(ex):
                continue
            raise
        draws.append((ll + log(0.25 * (0.5 if not t else 0.25)), events, t))
    norm = logsumexp([v for v, _, _ in draws])
    avg = Counter()
    assert np.isfinite(norm)
    for ll, events, t in draws:
        weight = np.exp(ll - norm)
        for e, p in events.items():
            avg[e] += weight * p
    return {
        "mixture": top(avg),
        "null_mass": sum(float(np.exp(v - norm)) for v, _, t in draws if t == 0),
        "states": len(draws),
    }


def integrate(base, inp, audit=False):
    species = (inp / "species.nwk").read_text()
    mapping = json.loads((inp / "mapping.json").read_text())
    tree = base["tree"]
    ml, plugin = posterior(species, mapping, tree, base["rates"])
    assert abs(ml - base["rec"]) < 1e-7
    if audit:
        from masses import SplitMasses, observed_splits

        g = shape(tree)
        kernel = SplitMasses(species, mapping, base["rates"])
        for s in observed_splits(g):
            check = kernel.evaluate(g, 0, s)
            assert abs(check[0] - ml) < 1e-7
            assert all(
                abs(plugin.get(key(e), 0) - p) < 1e-8 for e, p in check[3].items()
            )
    return dict(plugin=top(plugin), loglik=ml, **marginalize(species, mapping, tree))
