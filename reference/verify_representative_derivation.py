#!/usr/bin/env python3
"""A0 exact reference for partially marginalized undated/X1 derivations.

Development only. This is not native traceback, a complete-history MAP or a
production inference backend. Nonobserved side trees remain summed in E.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
import json
from math import comb
from pathlib import Path
import time

from verify_x1_channel import key, node, tips, trees


def linear_solve(matrix, source):
    n = len(source)
    a = [[Q(int(i == j)) - matrix[i][j] for j in range(n)] + [source[i]] for i in range(n)]
    for k in range(n):
        pivot = next((i for i in range(k, n) if a[i][k]), None)
        if pivot is None:
            raise ValueError("Singular hidden system")
        a[k], a[pivot] = a[pivot], a[k]
        denominator = a[k][k]
        a[k] = [x / denominator for x in a[k]]
        for i in range(n):
            if i != k:
                coefficient = a[i][k]
                a[i] = [x - coefficient * y for x, y in zip(a[i], a[k])]
    return tuple(row[-1] for row in a)


def certify(matrix):
    h = linear_solve(matrix, [Q(1)] * len(matrix))
    if any(x <= 0 for x in h):
        raise ValueError("No positive subcriticality certificate")
    ratios = [sum(matrix[i][j] * h[j] for j in range(len(h))) / h[i] for i in range(len(h))]
    if max(ratios) >= 1:
        raise ValueError("Hidden/offspring process is not certified subcritical")
    return max(ratios)


@dataclass(frozen=True)
class Arc:
    start: int
    end: int
    weight: Q
    event: str


def arc_matrix(size, arcs):
    matrix = [[Q(0) for _ in range(size)] for _ in range(size)]
    for arc in arcs:
        if arc.weight < 0:
            raise ValueError("Negative event weight")
        matrix[arc.start][arc.end] += arc.weight
    return matrix


def max_hidden(size, arcs, sources):
    """At most n-1 hidden steps suffice after the cycle-removal proof."""
    certify(arc_matrix(size, arcs))
    best = [(Q(0), ()) for _ in range(size)]
    for state, weight, event in sources:
        candidate = (weight, (event,))
        if weight > best[state][0] or (weight == best[state][0] and candidate[1] < best[state][1]):
            best[state] = candidate
    for _ in range(size - 1):
        previous = best[:]
        for arc in sorted(arcs, key=lambda a: (a.start, a.end, a.event)):
            value, suffix = previous[arc.end]
            candidate = (arc.weight * value, (arc.event,) + suffix)
            if candidate[0] > best[arc.start][0] or (candidate[0] == best[arc.start][0] > 0 and candidate[1] < best[arc.start][1]):
                best[arc.start] = candidate
    return tuple(best)


def enumerate_simple_paths(size, arcs, sources):
    """Independent DFS over every simple state path and each event alternative."""
    by_state, outgoing = defaultdict(list), defaultdict(list)
    for state, weight, event in sources:
        by_state[state].append((weight, (event,)))
    for arc in arcs:
        outgoing[arc.start].append(arc)
    def visit(state, seen):
        candidates = list(by_state[state])
        for arc in outgoing[state]:
            if arc.end not in seen:
                for weight, path in visit(arc.end, seen | {arc.end}):
                    candidates.append((arc.weight * weight, (arc.event,) + path))
        return candidates
    result = []
    for start in range(size):
        candidates = visit(start, {start})
        positive = [c for c in candidates if c[0] > 0]
        result.append(min(positive, key=lambda c: (-c[0], c[1])) if positive else (Q(0), ()))
    return tuple(result)


@dataclass
class Process:
    name: str
    children: tuple
    recipients: tuple
    ps: tuple
    pd: tuple
    pt: tuple
    pl: tuple
    rho: tuple
    empty: tuple
    leaf_states: dict
    origin: tuple

    def __post_init__(self):
        n = len(self.ps)
        offspring = [[Q(0) for _ in range(n)] for _ in range(n)]
        arcs = []
        for i in range(n):
            assert self.ps[i] + self.pd[i] + self.pt[i] + self.pl[i] == 1
            e = self.empty[i]
            expected = self.pl[i] + self.pd[i] * e * e
            offspring[i][i] += 2 * self.pd[i]
            # Ordered surviving-copy alternatives remain separate derivations.
            for side in (0, 1):
                arcs.append(Arc(i, i, self.pd[i] * e, f"D-hidden:{i}:{side}"))
            if self.recipients[i]:
                count = len(self.recipients[i])
                for recipient in self.recipients[i]:
                    expected += self.pt[i] * e * self.empty[recipient] / count
                    offspring[i][i] += self.pt[i] / count
                    offspring[i][recipient] += self.pt[i] / count
                    arcs.append(Arc(i, i, self.pt[i] * self.empty[recipient] / count, f"T-hidden-recipient:{i}:{recipient}"))
                    arcs.append(Arc(i, recipient, self.pt[i] * e / count, f"T-hidden-donor:{i}:{recipient}"))
            if self.children[i]:
                left, right = self.children[i]
                expected += self.ps[i] * self.empty[left] * self.empty[right]
                for child, sibling in ((left, right), (right, left)):
                    offspring[i][child] += self.ps[i]
                    arcs.append(Arc(i, child, self.ps[i] * self.empty[sibling], f"S-empty:{i}:{sibling}"))
            else:
                expected += self.ps[i] * (1 - self.rho[i])
            assert e == expected, (self.name, i, e, expected)
        self.offspring_bound = certify(offspring)
        self.arcs = tuple(a for a in arcs if a.weight)
        self.matrix = arc_matrix(n, self.arcs)
        self.hidden_bound = certify(self.matrix)
        assert sum(self.origin) == 1
        self.z = sum(self.origin[i] * (1 - self.empty[i]) for i in range(n))
        assert self.z > 0

    def close(self, sources, maximum):
        if maximum:
            value = max_hidden(len(self.ps), self.arcs, sources)
            independent = enumerate_simple_paths(len(self.ps), self.arcs, sources)
            assert value == independent, (self.name, value, independent)
            return tuple(x[0] for x in value)
        source = [Q(0)] * len(self.ps)
        for state, weight, _ in sources:
            source[state] += weight
        return linear_solve(self.matrix, source)

    def leaf(self, label, mapping, maximum):
        state = self.leaf_states[mapping[label]]
        return self.close([(state, self.ps[state] * self.rho[state], "detected:" + label)], maximum)

    def join(self, u, a, v, b, mapping, maximum):
        left, right = Counter(mapping[x] for x in a), Counter(mapping[x] for x in b)
        factor = Q(1)
        for species in left.keys() | right.keys():
            factor /= comb(left[species] + right[species], left[species])
        sources = []
        for i in range(len(self.ps)):
            for orientation in (0, 1):
                sources.append((i, factor * self.pd[i] * u[i] * v[i], f"D:{i}:{orientation}"))
            for recipient in self.recipients[i]:
                weight = factor * self.pt[i] / len(self.recipients[i])
                sources.append((i, weight * u[i] * v[recipient], f"T:{i}:{recipient}:0"))
                sources.append((i, weight * v[i] * u[recipient], f"T:{i}:{recipient}:1"))
            if self.children[i]:
                x, y = self.children[i]
                sources.append((i, factor * self.ps[i] * u[x] * v[y], f"S:{i}:0"))
                sources.append((i, factor * self.ps[i] * v[x] * u[y], f"S:{i}:1"))
        return self.close(sources, maximum)

    def finish(self, values, maximum):
        terms = [self.origin[i] * values[i] for i in range(len(values))]
        return (max(terms) if maximum else sum(terms)) / self.z


def processes():
    return [
        Process("one_species_DL", ((),), ((),), (Q(21, 32),), (Q(1, 10),), (Q(0),), (Q(39, 160),), (Q(1),), (Q(1, 4),), {"A": 0}, (Q(1),)),
        Process("two_species_DL", ((1, 2), (), ()), ((), (), ()), (Q(9, 10),) * 3, (Q(1, 10),) * 3, (Q(0),) * 3, (Q(0),) * 3, (Q(1),) * 3, (Q(0),) * 3, {"A": 1, "B": 2}, (Q(1, 3),) * 3),
        Process("two_species_sampled_DTL", ((1, 2), (), ()), ((), (2,), (1,)), (Q(1), Q(4, 5), Q(4, 5)), (Q(0),) * 3, (Q(0), Q(1, 5), Q(1, 5)), (Q(0),) * 3, (Q(1), Q(7, 16), Q(7, 16)), (Q(1, 4), Q(1, 2), Q(1, 2)), {"A": 1, "B": 2}, (Q(1, 3),) * 3),
    ]


@lru_cache(None)
def channel_histories(h, eta):
    """Forward X1 enumerator retains distinct paths even for the same output G."""
    if isinstance(h, str):
        return ((h, Q(1), ()),)
    eligible = [i for i in (0, 1) if not isinstance(h[i], str)]
    result = []
    if not eligible or eta < 1:
        for (a, pa, ba), (b, pb, bb) in product(channel_histories(h[0], eta), channel_histories(h[1], eta)):
            result.append((node(a, b), (1 - eta if eligible else 1) * pa * pb, ba + bb))
    if eta > 0:
        for side in eligible:
            ab, c = h[side], h[1 - side]
            a, b = ab
            consumed = (tips(h), tips(ab))
            for (aa, pa, ba), (bb, pb, bblocks), (cc, pc, bc) in product(channel_histories(a, eta), channel_histories(b, eta), channel_histories(c, eta)):
                blocks = (consumed,) + ba + bblocks + bc
                flattened = [clade for pair in blocks for clade in pair]
                assert len(flattened) == len(set(flattened)), "Overlapping consumed X1 nodes"
                weight = eta / (2 * len(eligible)) * pa * pb * pc
                result.append((node(node(aa, cc), bb), weight, blocks))
                result.append((node(node(bb, cc), aa), weight, blocks))
    return tuple(result)


def evaluators(process, mapping, eta, maximum):
    @lru_cache(None)
    def base(h):
        if isinstance(h, str):
            return process.leaf(h, mapping, maximum)
        return process.join(base(h[0]), tips(h[0]), base(h[1]), tips(h[1]), mapping, maximum)
    @lru_cache(None)
    def inside(g):
        if isinstance(g, str):
            return process.leaf(g, mapping, maximum)
        l, r = g
        eligible = [i for i in (0, 1) if not isinstance(g[i], str)]
        no_block = process.join(inside(l), tips(l), inside(r), tips(r), mapping, maximum)
        terms = [tuple((1 - eta if eligible else 1) * x for x in no_block)]
        for side in eligible:
            ab, c = g[side], g[1 - side]
            a, b = ab
            for first, remaining in ((a, b), (b, a)):
                raw = process.join(inside(first), tips(first), inside(c), tips(c), mapping, maximum)
                # raw B is not X-applied at the consumed internal node.
                outer = process.join(raw, tuple(sorted(tips(first) + tips(c))), inside(remaining), tips(remaining), mapping, maximum)
                latent_eligible = 1 + int(not isinstance(remaining, str))
                terms.append(tuple(eta / (2 * latent_eligible) * x for x in outer))
        reducer = max if maximum else sum
        return tuple(reducer(term[i] for term in terms) for i in range(len(process.ps)))
    return base, inside


def run(max_leaves):
    start = time.perf_counter()
    records = []
    ps = processes()
    for process in ps:
        for n in range(1, max_leaves + 1):
            labels = tuple(f"g{i}" for i in range(n))
            mapping = {label: ("A" if len(process.leaf_states) == 1 else ("A", "A", "B", "B", "A", "B")[i]) for i, label in enumerate(labels)}
            shapes = trees(labels)
            for eta in (Q(0), Q(1, 4), Q(2, 3), Q(1)):
                summed_base, summed_inside = evaluators(process, mapping, eta, False)
                max_base, max_inside = evaluators(process, mapping, eta, True)
                summed, maximum = defaultdict(Q), defaultdict(Q)
                for h in shapes:
                    histories = channel_histories(h, eta)
                    assert sum(weight for _, weight, _ in histories) == 1
                    raw_sum, raw_max = process.finish(summed_base(h), False), process.finish(max_base(h), True)
                    for g, weight, _ in histories:
                        summed[g] += raw_sum * weight
                        maximum[g] = max(maximum[g], raw_max * weight)
                for g in shapes:
                    actual_sum = process.finish(summed_inside(g), False)
                    actual_max = process.finish(max_inside(g), True)
                    assert actual_sum == summed[g], (process.name, n, eta, key(g), "sum")
                    assert actual_max == maximum[g], (process.name, n, eta, key(g), "max")
                    assert actual_max <= actual_sum
                    if eta == 0:
                        assert actual_max == process.finish(max_base(g), True)
                records.append({"process": process.name, "leaves": n, "eta": str(eta), "topologies": len(shapes), "summed": "exact_pass", "maximum_derivation": "exact_pass"})
    # A sum-heavy origin state need not contain the largest derivation.
    sources = [(0, Q(3, 10), "a"), (0, Q(3, 10), "b"), (1, Q(1, 2), "c")]
    result = max_hidden(2, (), sources)
    assert result[1][0] > result[0][0] and Q(3, 5) > Q(1, 2)
    try:
        max_hidden(1, (Arc(0, 0, Q(1), "unit-cycle"),), [(0, Q(1), "leaf")])
    except ValueError:
        pass
    else:
        raise AssertionError("Uncertified cycle accepted")
    return {"stage": "A0", "status": "passed", "arithmetic": "exact fractions.Fraction", "max_leaves": max_leaves,
        "cases": len(records), "topology_cases": sum(r["topologies"] for r in records), "records": records,
        "process_certificates": [{"name": p.name, "offspring_bound": str(p.offspring_bound), "hidden_bound": str(p.hidden_bound)} for p in ps],
        "limitations": ["Development reference only; native representative traceback is not implemented.", "Nonobserved side histories are marginalized in E; this is not full R MAP or marginal H MAP.", "Only three rational undated configurations and at most five leaves are exercised.", "Dated histories, posterior samples/expectations, numerical production precision and large-scale runtime are not validated."],
        "seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-leaves", type=int, default=5, choices=range(1, 6))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output and args.output.resolve().is_relative_to((Path(__file__).resolve().parents[1] / "aioi_codex_spec_v0.3.0").resolve()):
        parser.error("Cannot overwrite the preserved specification bundle")
    result = run(args.max_leaves)
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
