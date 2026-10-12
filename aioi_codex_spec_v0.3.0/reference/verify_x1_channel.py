#!/usr/bin/env python3
"""aioi X1 mathematical reference; NOT a aioi inference implementation.

Uses only Python's standard library. Enumerates rooted, unordered, leaf-labelled
binary trees. Tests normalization of the forward non-overlapping NNI channel and
an inverse inside recurrence against explicit convolution over all latent trees.
The inside operator here is an arbitrary symmetric, nonnegative bilinear operator,
not a DTL engine. Exact agreement validates the channel algebra, not DTL biology,
numerical integration, parameter inference, or performance at production scales.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, product
from math import comb
import json
from pathlib import Path
import time
from typing import Union

Tree = Union[str, tuple['Tree', 'Tree']]
Vec = tuple[Q, Q]
ZERO: Vec = (Q(0), Q(0))

@lru_cache(None)
def key(t: Tree) -> str:
    return t if isinstance(t, str) else '(' + key(t[0]) + ',' + key(t[1]) + ')'

def node(a: Tree, b: Tree) -> Tree:
    return (a, b) if key(a) < key(b) else (b, a)

@lru_cache(None)
def tips(t: Tree) -> tuple[str, ...]:
    return (t,) if isinstance(t, str) else tuple(sorted(tips(t[0]) + tips(t[1])))

@lru_cache(None)
def trees(labels: tuple[str, ...]) -> tuple[Tree, ...]:
    if len(labels) == 1:
        return (labels[0],)
    out = []
    # Exactly one side contains the smallest label; this avoids plane-tree duplicates.
    first, rest = labels[0], labels[1:]
    for k in range(len(rest)):
        for extra in combinations(rest, k):
            left = (first,) + extra
            right = tuple(x for x in rest if x not in extra)
            for a, b in product(trees(left), trees(right)):
                out.append(node(a, b))
    return tuple(sorted(out, key=key))

@lru_cache(None)
def channel(h: Tree, eta: Q) -> tuple[tuple[Tree, Q], ...]:
    if isinstance(h, str):
        return ((h, Q(1)),)
    eligible = [i for i in (0, 1) if not isinstance(h[i], str)]
    if not eligible:
        return ((h, Q(1)),)
    out: dict[Tree, Q] = defaultdict(Q)
    # No block: process the two children independently.
    if eta < 1:
        for (a, pa), (b, pb) in product(channel(h[0], eta), channel(h[1], eta)):
            out[node(a, b)] += (1 - eta) * pa * pb
    # A block consumes this root and one internal child; recurse only at its 3 boundaries.
    if eta > 0:
        for i in eligible:
            ab = h[i]
            assert isinstance(ab, tuple)
            a, b, c = ab[0], ab[1], h[1 - i]
            weight = eta / (2 * len(eligible))
            for (aa, pa), (bb, pb), (cc, pc) in product(
                channel(a, eta), channel(b, eta), channel(c, eta)
            ):
                p = weight * pa * pb * pc
                out[node(node(aa, cc), bb)] += p
                out[node(node(bb, cc), aa)] += p
    return tuple(sorted(out.items(), key=lambda kv: key(kv[0])))

def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])

def scale(c: Q, v: Vec) -> Vec:
    return (c * v[0], c * v[1])

def raw_join(u: Vec, v: Vec) -> Vec:
    # Arbitrary symmetric nonnegative bilinear map; intentionally not associative.
    cross = u[0] * v[1] + u[1] * v[0]
    return (u[0]*v[0]/5 + cross/7 + u[1]*v[1]/11,
            u[0]*v[0]/13 + cross/17 + u[1]*v[1]/19)

def make_inside_functions(species: dict[str, str], eta: Q, factorial_scaled: bool):
    def leaf(label: str) -> Vec:
        return {'A': (Q(2, 3), Q(1, 3)),
                'B': (Q(1, 3), Q(2, 3)),
                'C': (Q(3, 5), Q(2, 5))}[species[label]]

    @lru_cache(None)
    def join_factor(a: tuple[str, ...], b: tuple[str, ...]) -> Q:
        if not factorial_scaled:
            return Q(1)
        ca = Counter(species[x] for x in a)
        cb = Counter(species[x] for x in b)
        denominator = 1
        for s in ca.keys() | cb.keys():
            denominator *= comb(ca[s] + cb[s], ca[s])
        return Q(1, denominator)

    def join(u: Vec, a: tuple[str, ...], v: Vec, b: tuple[str, ...]) -> Vec:
        return scale(join_factor(a, b), raw_join(u, v))

    @lru_cache(None)
    def base(h: Tree) -> Vec:
        if isinstance(h, str):
            return leaf(h)
        a, b = h
        return join(base(a), tips(a), base(b), tips(b))

    @lru_cache(None)
    def inside(g: Tree) -> Vec:
        if isinstance(g, str):
            return leaf(g)
        left, right = g
        eligible = [i for i in (0, 1) if not isinstance(g[i], str)]
        c0 = Q(1) if not eligible else 1 - eta
        out = scale(c0, join(inside(left), tips(left), inside(right), tips(right)))
        for i in eligible:
            ab = g[i]
            assert isinstance(ab, tuple)
            a, b, c = ab[0], ab[1], g[1 - i]
            fa, fb, fc = inside(a), inside(b), inside(c)
            # Inverse resolution H=((A,C),B): the latent root has
            # 1 + internal(B) eligible children. Use LATENT, not output, eligibility.
            ac = join(fa, tips(a), fc, tips(c))
            term1 = join(ac, tuple(sorted(tips(a)+tips(c))), fb, tips(b))
            p1 = eta / (2 * (1 + int(not isinstance(b, str))))
            # Inverse resolution H=((B,C),A).
            bc = join(fb, tips(b), fc, tips(c))
            term2 = join(bc, tuple(sorted(tips(b)+tips(c))), fa, tips(a))
            p2 = eta / (2 * (1 + int(not isinstance(a, str))))
            out = add(out, add(scale(p1, term1), scale(p2, term2)))
        return out
    return base, inside

def run(max_leaves: int) -> dict:
    started = time.perf_counter()
    records = []
    eta_values = (Q(0), Q(1, 4), Q(2, 3), Q(1))
    expected_tree_counts = {1: 1, 2: 1, 3: 3, 4: 15, 5: 105, 6: 945, 7: 10395}
    for n in range(1, max_leaves + 1):
        labels = tuple(f'g{i}' for i in range(n))
        ts = trees(labels)
        assert len(ts) == expected_tree_counts[n]
        species = {label: ('A', 'A', 'B', 'C', 'B', 'A', 'C')[i]
                   for i, label in enumerate(labels)}
        for eta in eta_values:
            forward = {h: channel(h, eta) for h in ts}
            for h, distribution in forward.items():
                assert sum((p for _, p in distribution), Q(0)) == 1
                assert all(p >= 0 and tips(g) == labels for g, p in distribution)
                if eta == 0:
                    assert distribution == ((h, Q(1)),)
            for use_scaling in (False, True):
                base, inside = make_inside_functions(species, eta, use_scaling)
                explicit: dict[Tree, Vec] = {g: ZERO for g in ts}
                for h in ts:
                    w = base(h)
                    for g, p in forward[h]:
                        explicit[g] = add(explicit[g], scale(p, w))
                for g in ts:
                    assert inside(g) == explicit[g], (
                        n, str(eta), use_scaling, key(g), inside(g), explicit[g])
                assert sum((v[0] for v in explicit.values()), Q(0)) == sum(
                    (base(h)[0] for h in ts), Q(0))
                assert sum((v[1] for v in explicit.values()), Q(0)) == sum(
                    (base(h)[1] for h in ts), Q(0))
            records.append({'leaves': n, 'rooted_topologies': len(ts),
                            'eta': str(eta), 'row_normalization': 'exact_pass',
                            'inverse_inside_unscaled': 'exact_pass',
                            'inverse_inside_factorial_scaled': 'exact_pass'})
    return {
        'test': 'aioi X1 channel algebra', 'reference_version': '1.0',
        'status': 'passed', 'arithmetic': 'fractions.Fraction (exact rational)',
        'max_leaves': max_leaves, 'parameter_cases': len(records),
        'topology_parameter_checks': sum(r['rooted_topologies'] for r in records),
        'limitations': [
            'The bilinear test operator is not a DTL process.',
            'This does not validate biological calibration or production-scale speed.',
            'This does not validate the dated or undated DTL equations or their solvers.',
            'Multi-layer X and species-branch-dependent X are not tested.'
        ], 'records': records, 'elapsed_seconds': round(time.perf_counter()-started, 3)
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-leaves', type=int, default=5, choices=range(1, 8))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = run(args.max_leaves)
    text = json.dumps(report, indent=2) + '\n'
    if args.output:
        args.output.write_text(text, encoding='utf-8')
    print(text)

if __name__ == '__main__':
    main()
