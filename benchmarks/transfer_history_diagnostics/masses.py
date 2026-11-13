"""Exact fixed-root masses of mutually exclusive outcomes at one latent split."""

from collections import Counter
from functools import lru_cache
from math import comb, prod

import numpy as np

from event_counts import CountInside, signature, tips
from event_accuracy import species_clades


class SplitMasses:
    def __init__(self, species, mapping, rates):
        self.base = CountInside(species, mapping, rates)
        self.branches = species_clades(species)
        self.closure = np.linalg.solve(self.base.system, np.eye(self.base.n))
        self.pt = np.zeros((self.base.n, self.base.n))
        self.placements = []
        for i, recipients in enumerate(self.base.rec):
            for j in recipients:
                self.pt[i, j] = self.base.pt[i] / len(recipients)
                if self.pt[i, j] > 0:
                    self.placements.append((i, j))
        # Each off-diagonal entry is a single S1 or T1 alternative. A
        # species child is never an incomparable recipient. Contracting self
        # loops cannot improve the maximum, and every other cycle contracts.
        self.max_closure = self.base.a[:, :, 0].copy()
        np.fill_diagonal(self.max_closure, 1.)
        for i in range(self.base.n):
            self.max_closure = np.maximum(
                self.max_closure, self.max_closure[:, i:i+1] * self.max_closure[i:i+1, :])

    def evaluate(self, tree, eta, daughters, *, maximize=False):
        base = self.base
        # Columns 0–3 are total, duplication, speciation and absent.
        # Remaining columns distinguish exact directed placements.
        indices = {(o, i, j): k for k, (o, i, j) in enumerate(
            ((o, i, j) for o in range(2) for i, j in self.placements), start=4)}
        width = 4 + len(indices)

        def combine(a, b):
            return np.maximum(a, b) if maximize else a + b

        def project(matrix, value):
            if maximize:
                return (matrix[:, :, None] * value[None, :, :]).max(axis=1)
            return matrix @ value

        def multiply(a, b):
            value = a * b[..., :1]
            for part in (slice(1, 3), slice(4, None)):
                value[..., part] = combine(value[..., part], a[..., :1] * b[..., part])
            value[..., 3] = a[..., 3] * b[..., 3]
            return value

        def join(a, at, b, bt):
            if at > bt:
                a, at, b, bt = b, bt, a, at
            ca, cb = (Counter(base.mapping[x] for x in ts) for ts in (at, bt))
            scale = prod(1 / comb(ca[s] + cb[s], ca[s]) for s in ca.keys() | cb.keys())
            dup = (1 if maximize else 2) * base.pd[:, None] * multiply(a, b)
            source = combine(combine(dup, multiply(a, project(self.pt, b))),
                             multiply(b, project(self.pt, a)))
            if (at, bt) == daughters:
                source[:, 1] = combine(source[:, 1], dup[:, 0])
                for (o, i, j), k in indices.items():
                    donor, recipient = (a, b) if o == 0 else (b, a)
                    source[i, k] = combine(source[i, k], self.pt[i, j] * donor[i, 0] * recipient[j, 0])
            for i, children in enumerate(base.children):
                if children:
                    j, k = children
                    speciation = base.ps[i] * combine(multiply(a[j], b[k]), multiply(b[j], a[k]))
                    source[i] = combine(source[i], speciation)
                    if (at, bt) == daughters:
                        source[i, 2] = combine(source[i, 2], speciation[0])
            if (at, bt) == daughters:
                source[:, 3] = 0.
            return project(self.max_closure if maximize else self.closure, source * scale)

        @lru_cache(maxsize=None)
        def inside(g):
            if isinstance(g, str):
                i = base.leaves[base.mapping[g]]
                value = np.zeros((base.n, width))
                value[i, 0] = base.ps[i] * base.rho[i]
                value[i, 3] = value[i, 0]
                return project(self.max_closure if maximize else self.closure, value)
            a, b = g
            value = join(inside(a), tips(a), inside(b), tips(b))
            if any(not isinstance(c, str) for c in g):
                value *= 1 - eta
            for ab, c in (g, g[::-1]):
                if eta == 0 or isinstance(ab, str):
                    continue
                for first, other in (ab, ab[::-1]):
                    raw = join(inside(first), tips(first), inside(c), tips(c))
                    genes = tuple(sorted(tips(first) + tips(c)))
                    outer = join(raw, genes, inside(other), tips(other))
                    value = combine(value, eta / (2 * (1 + int(not isinstance(other, str)))) * outer)
            return value

        value = inside(tree)
        result = (base.q[:, None] * value).max(axis=0) if maximize else base.q @ value
        if result[0] <= 0:
            return None
        log_likelihood = np.log(result[0]) - np.log1p(-base.q @ base.e)
        assert np.min(result) >= -1e-12 * result[0]
        post = np.maximum(result[1:] / result[0], 0)
        if maximize:
            assert abs(max(post) - 1.) < 2e-11
        else:
            assert abs(post.sum() - 1.) < 2e-11
        directed = {(daughters[o], daughters[1 - o], self.branches[i], self.branches[j]): float(post[k-1])
                    for (o, i, j), k in indices.items() if post[k-1] > 0}
        return float(log_likelihood), float(post[0]), float(post[1]), directed, float(post[2])


def observed_splits(g):
    if isinstance(g, str):
        return set()
    return {signature(g)} | observed_splits(g[0]) | observed_splits(g[1])
