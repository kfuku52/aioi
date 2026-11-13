"""Fixed-root X1 representative decoder with a local DTL evidence requirement."""

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from math import comb, log, prod

import numpy as np

from event_accuracy import empty, finish, key
from event_counts import tips
from masses import SplitMasses


@dataclass(frozen=True)
class Trace:
    weight: float
    children: tuple = ()
    event: tuple = ()


def decode(kernel, tree, eta, evidence_ratio=None):
    base = kernel.base
    stats = Counter()
    ordered = tuple(sorted(range(base.n), key=lambda i: kernel.branches[i]))
    blocked = Trace(0.)

    def close(values):
        best = list(values)
        for i in ordered:
            j = max(ordered, key=lambda j: kernel.max_closure[i, j] * values[j].weight)
            weight = kernel.max_closure[i, j] * values[j].weight
            if weight > best[i].weight:
                best[i] = Trace(weight, (values[j],))
        return tuple(best)

    def join(a, a_tips, b, b_tips):
        ac, bc = (Counter(base.mapping[x] for x in genes) for genes in (a_tips, b_tips))
        scale = prod(1 / comb(ac[s] + bc[s], ac[s]) for s in ac.keys() | bc.keys())
        result = []
        pair = tuple(sorted((a_tips, b_tips)))
        for i in range(base.n):
            options = [(base.pd[i], a[i], b[i], ("D", (pair, kernel.branches[i])))]
            if base.children[i]:
                j, k = base.children[i]
                options.extend(((base.ps[i], a[j], b[k], ()), (base.ps[i], b[j], a[k], ())))
            for j in sorted(base.rec[i], key=lambda j: kernel.branches[j]):
                edge = (kernel.branches[i], kernel.branches[j])
                options.extend(((kernel.pt[i, j], a[i], b[j], ("T", (a_tips, b_tips, *edge))),
                                (kernel.pt[i, j], b[i], a[j], ("T", (b_tips, a_tips, *edge)))))
            p, left, right, event = max(options, key=lambda o: o[0] * o[1].weight * o[2].weight)
            weight = scale * p * left.weight * right.weight
            result.append(Trace(weight, (left, right), event) if weight > 0 else blocked)
        return close(result)

    @lru_cache(maxsize=None)
    def inside(g):
        if isinstance(g, str):
            i = base.leaves[base.mapping[g]]
            return close([Trace(base.ps[i] * base.rho[i]) if j == i else blocked for j in range(base.n)])
        u, v = g
        retain = join(inside(u), tips(u), inside(v), tips(v))
        eligible = any(not isinstance(c, str) for c in g)
        if not eligible or eta == 0:
            return retain
        changes = []
        for ab, c in (g, g[::-1]):
            if isinstance(ab, str):
                continue
            for first, other in (ab, ab[::-1]):
                raw = join(inside(first), tips(first), inside(c), tips(c))
                joined = tuple(sorted(tips(first) + tips(c)))
                outer = join(raw, joined, inside(other), tips(other))
                x = ("X", (tips(g), joined, tips(ab), tips(c)))
                changes.append((outer, eta / (2 * (1 + int(not isinstance(other, str)))), x))
        result = []
        for i, same in enumerate(retain):
            admissible = [(r[i], p, x) for r, p, x in changes if evidence_ratio is None
                          or r[i].weight > evidence_ratio * same.weight]
            stats["state_opportunities"] += 1
            stats["permitted_alternatives"] += len(admissible)
            factor = 1. if evidence_ratio is not None and not admissible else 1 - eta
            options = [(same, factor, ())] + admissible
            trace, weight, event = max(options, key=lambda o: o[0].weight * o[1])
            result.append(Trace(trace.weight * weight, (trace,), event))
        return tuple(result)

    values = inside(tree)
    i = max(ordered, key=lambda j: base.q[j] * values[j].weight)
    score = base.q[i] * values[i].weight
    if score <= 0:
        return None
    events = empty()

    def collect(trace):
        if trace.event:
            name, feature = trace.event
            events[name].append(key(feature))
        for child in trace.children:
            collect(child)

    collect(values[i])
    return {"log_weight": log(score) - np.log1p(-base.q @ base.e),
            "events": finish(events), "states": dict(stats)}
