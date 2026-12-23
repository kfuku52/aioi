"""Independent finite enumerations and pinned CLI checks for xc_opportunity."""
import argparse
from collections import Counter
import csv
from itertools import combinations, permutations, product
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

import trees
import xc_opportunity as x


def enumerate_dl(gene, mapping, duplication, loss):
    """Flat Cartesian product of all visible event placements, then route edges."""
    g, root = trees.parse(gene)
    tips, groups = trees.leaf_sets((g, root))
    s, crown = trees.parse(x.P["species"])
    _, clade = trees.leaf_sets((s, crown))
    label = {u: "".join(sorted(c)) for u, c in groups.items()}
    leaf = {v["label"]: i for i, v in enumerate(s) if not v["children"]}
    taxon = dict(zip(x.TIPS, mapping))
    fixed = {u: leaf[taxon[v["label"]]] for u, v in enumerate(g) if not v["children"]}
    weight = 1 + duplication + loss
    # Iterate empty-subtree probabilities from zero and sum the loop series
    # explicitly. These iteration budgets are for the three small test priors.
    extinct = [0.] * len(s)
    for _ in range(150):
        last = extinct
        extinct = [(loss + duplication * last[i]**2 +
                   (math.prod(last[j] for j in n["children"]) if n["children"] else 0))
                   / weight for i, n in enumerate(s)]
    np.testing.assert_allclose(last, extinct, atol=1e-15, rtol=0)
    loop = [math.fsum((2*duplication*e/weight)**k for k in range(100)) for e in extinct]

    # route[start,end] includes both endpoints, with one lost sibling
    # for each speciation bypassed. Trace backwards via parent pointers.
    route = {}
    for end in clade:
        i = end
        visited = set()
        p = 1.
        while True:
            p *= loop[i]
            if s[i]["children"]:
                visited.add(i)
            route[i, end] = (p, frozenset(visited))
            parent = s[i]["parent"]
            if parent is None:
                break
            other, = set(s[parent]["children"]) - {i}
            p *= extinct[other] / weight
            i = parent

    # Each ordered D assignment appears separately. S assignments are
    # disjoint because the observed children must reach their own taxa.
    options = []
    for i, node in enumerate(s):
        options.extend([(i, (i, i), duplication / weight)] * 2)
        options.extend((i, pair, 1 / weight) for pair in permutations(node["children"], 2))
    internal = [u for u in groups if u not in fixed]
    candidates = [(a, b) for a, b in permutations(groups, 2) if groups[a].isdisjoint(groups[b])]
    weights = Counter()
    multiple = False
    for placements in product(options, repeat=len(internal)):
        finish = fixed | {u: event[0] for u, event in zip(internal, placements)}
        start = {}
        for u, (_, pair, _) in zip(internal, placements):
            start.update(zip(g[u]["children"], pair))
        if any((src, finish[u]) not in route for u, src in start.items()):
            continue
        mass = math.prod(e[2] for e in placements) / weight**len(tips)
        visits = {}
        for u, src in start.items():
            prob, visits[u] = route[src, finish[u]]
            mass *= prob
        if not mass:
            continue
        pairs = set()
        for a, b in candidates:
            shared = visits[a] & visits[b]
            if shared:
                pairs.add((label[a], label[b]))
                multiple |= len(shared) > 1
        for origin in clade:
            if (origin, finish[root]) in route:
                weights[frozenset(pairs)] += mass * route[origin, finish[root]][0] / len(s)
    total = math.fsum(weights.values())
    z = 1 - sum(extinct)/len(s)
    for count in Counter(mapping).values():
        z *= math.factorial(count)
    return math.log(total/z), {k: v/total for k, v in weights.items()}, multiple


def brute_jc(tree, data, pair=None):
    """Sum explicit base assignments on a rewired edge list, including unary nodes."""
    g, root = trees.parse(tree)
    _, desc = trees.leaf_sets((g, root))
    ids = {"".join(sorted(v)): u for u, v in desc.items()}
    edges = {i: (v["parent"], v["length"]) for i, v in enumerate(g) if i != root}
    hidden = [i for i, v in enumerate(g) if v["children"]]
    if pair:
        donor, rec = map(ids.get, pair)
        above, length = edges.pop(donor)
        _, old = edges.pop(rec)
        mid = len(g)
        hidden.append(mid)
        edges[mid] = above, length/2
        edges[donor] = mid, length/2
        edges[rec] = mid, old/2 + x.P["distance"]
    states = np.array(list(product(range(4), repeat=len(hidden)))).T
    assignments = {i: v[:, None] for i, v in zip(hidden, states)}
    assignments.update({ids[t]: row[None, :] for t, row in zip(x.TIPS, data)})
    prob = np.full((states.shape[1], data.shape[1]), .25)
    for child, (parent, length) in edges.items():
        eq = assignments[parent] == assignments[child]
        prob *= .25 + (eq - .25) * math.exp(-length*4/3)
    return prob.sum(axis=0)


def all_intervals(gains):
    ratios = np.exp(gains)
    terms = {}
    norm = 0.
    q = 1 - 1 / x.P["mean_length"]
    for a, b in combinations(range(len(ratios)+1), 2):
        weight = q**(b-a-1)
        terms[a+1, b] = weight * math.prod(ratios[a:b])
        norm += weight
    best = max(terms.values())
    ties = [k for k, v in terms.items() if math.log(best / v) <= 1e-12]
    return sum(terms.values())/norm, min(ties, key=lambda k: (k[1], k[0]))


def short_data():
    return np.array([[int(i) for i in v] for v in ("03102033", "01102133", "01231322", "13001113")])


class TestOpportunity(unittest.TestCase):
    def test_cartesian_law(self):
        errors = Counter()
        checked = 0
        for name, case in x.cases():
            for key, dl in x.P["priors_DL"].items():
                with self.subTest(case=name, prior=key):
                    args = case["background"], case["mapping"], *dl
                    law = x.integrate(*args)
                    log_dl, sets, multiple = enumerate_dl(*args)
                    self.assertLess(abs(law.log_dl-log_dl), 1e-8)
                    self.assertEqual(set(law.sets), set(sets))
                    if name == "retained":
                        self.assertTrue(multiple)
                        self.assertEqual(law.lca, {("ab","cd"), ("cd","ab")})
                        self.assertAlmostEqual(law.inclusion["ab","cd"], 1)
                    for group, p in sets.items():
                        checked += 1
                        errors["sets"] = max(errors["sets"], abs(law.sets[group]-p))
                        self.assertLess(abs(law.sets[group]-p), 1e-10)
                        for a, b in group:
                            self.assertTrue(set(a).isdisjoint(b))
                            self.assertIn((b, a), group)
                    null = sets.get(frozenset(), 0)
                    errors["empty"] = max(errors["empty"], abs(law.sets.get(frozenset(), 0)-null))
                    self.assertAlmostEqual(sum(law.share.values())+null, 1, delta=1e-10)
                    self.assertEqual(set(law.inclusion), set().union(*sets))
                    for pair, inc in law.inclusion.items():
                        included = sum(v for k,v in sets.items() if pair in k)
                        allocated = sum(v/len(k) for k,v in sets.items() if pair in k)
                        errors["inclusion"] = max(errors["inclusion"], abs(inc-included))
                        errors["share"] = max(errors["share"], abs(law.share[pair]-allocated))
                        self.assertAlmostEqual(inc, included, delta=1e-10)
                        self.assertAlmostEqual(law.share[pair], allocated, delta=1e-10)
                    if name in ("recent", "split"):
                        self.assertTrue(0 < null < 1)
                    if key == "base" and "source" in case:
                        self.assertEqual(len(law.expanded), case["ordered_pairs"])
        print(checked, "pair sets, max absolute probability errors", dict(errors))

    def test_full_null_and_impossible(self):
        g = dict(x.cases())["recent"]["background"]
        only = x.integrate(g, "AAAA", .1, 0.)
        self.assertEqual(only.sets, {frozenset(): 1.})
        self.assertFalse(only.share)
        self.assertEqual(x.mix({}, {}, 1.), x.Result(0., {}, 0.))
        with self.assertRaisesRegex(ValueError, "impossible"):
            x.integrate(g, "AAAA", 0., .1)
        with self.assertRaisesRegex(ValueError, "subcritical"):
            x.integrate(g, "AAAA", 1.2, .1)

    def test_ratio_and_null_integration(self):
        data = short_data()
        indices = np.ravel_multi_index(data, (4,)*4)
        errors = Counter()
        checked = 0
        for name, c in x.cases():
            with self.subTest(case=name):
                gene = c["background"]
                laws, _, gains = x.models(gene, c["mapping"])
                bg = brute_jc(gene, data)
                expected, scans = {}, {}
                for pair, values in gains.items():
                    checked += 1
                    ratio = np.log(brute_jc(gene, data, pair) / bg)
                    gain = values[indices]
                    errors["site"] = max(errors["site"], float(max(abs(gain-ratio))))
                    np.testing.assert_allclose(gain, ratio, rtol=0, atol=1e-8)
                    expected[pair], best = all_intervals(ratio)
                    scans[pair] = x.tract(gain)
                    errors["pair"] = max(errors["pair"], abs(math.log(expected[pair])-scans[pair][0]))
                    self.assertAlmostEqual(math.log(expected[pair]), scans[pair][0], delta=1e-8)
                    self.assertEqual(best, scans[pair][1])
                # Do the tract sum first in each history, with identity on empty histories.
                for prior, law in laws.items():
                    _, sets, _ = enumerate_dl(gene, c["mapping"], *x.P["priors_DL"][prior])
                    marginal = sum(prob * (sum(expected[p] for p in k)/len(k) if k else 1)
                                   for k, prob in sets.items())
                    actual = x.mix(scans, law.share, law.sets.get(frozenset(), 0))
                    errors["weighted"] = max(errors["weighted"], abs(actual.score-math.log(marginal)))
                    self.assertAlmostEqual(actual.score, math.log(marginal), delta=1e-8)
                    if frozenset() in sets:
                        omitted = math.log(marginal-sets[frozenset()])
                        self.assertGreater(abs(actual.score - omitted), .01)
        print(checked, "directed grafts, max absolute log errors", dict(errors))

    def test_plants(self):
        for name, case in x.cases():
            with self.subTest(case=name):
                target = tuple(case["direction"])
                law = x.integrate(case["background"], case["mapping"], .1, .2)
                self.assertGreater(law.share[target], 0)
                graft = brute_jc(case["graft"], x.PATTERNS)
                np.testing.assert_allclose(np.log(graft), x.emissions(case["background"], target),
                                           rtol=0, atol=1e-8)
                sample = x.samples(case, 7)
                lo, hi = x.P["tract"]
                for kind in ("terminal", "ancestral"):
                    diff = sample[kind] != sample["null"]
                    self.assertFalse(diff[:, :lo-1].any() or diff[:, hi:].any())
                    self.assertTrue(diff.any())
                    if kind == "terminal":
                        self.assertEqual(np.flatnonzero(diff.any(axis=1)).tolist(),
                                         [x.TIPS.index(case["terminal"][1])])

    def test_native(self):
        errors = Counter()
        count = 0
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            for name, c in x.cases():
                with self.subTest(case=name):
                    model = x.models(c["background"], c["mapping"])
                    for data in (short_data(), x.samples(c, 5)["ancestral"]):
                        outputs = list(x.evaluate(EXE, Path(temp), c["background"],
                                                  c["mapping"], data, model, errors))
                        self.assertEqual(len(outputs), len(x.P["priors_DL"]))
                        for _, results, _ in outputs:
                            self.assertEqual(set(results), set(x.METHODS))
                            self.assertTrue(all(math.isfinite(r.score) for r in results.values()))
                            count += 2
        self.assertEqual(set(errors), {"sequence", "DL", "tract", "whole"})
        print(count, "CLI evaluations, max absolute log errors", dict(errors))

    def test_decisions(self):
        self.assertEqual(x.tract(np.array([1., -10., 1. + 1e-14]))[1], (1, 1))
        self.assertEqual(x.tract(np.array([1., -10., 1. + 1e-10]))[1], (3, 3))
        pair = ("a", "cd")
        lo, hi = x.P["tract"]
        ok = x.Result(x.CUTOFF+1, {pair: (lo, hi)}, 0)
        boundary = x.Result(x.CUTOFF, {pair: (lo, hi)}, 0)
        self.assertFalse(x.metric(boundary, 0, ok, pair)["calls"])
        stats = x.metric(ok, ok.score, boundary, pair)
        self.assertTrue(stats["gain"] and stats["joint"])
        self.assertFalse(stats["beat_tip"])
        tied = x.mix({p: (5., (lo, hi), 3.) for p in (pair, pair[::-1])},
                     {pair:.5, pair[::-1]:.5}, 0)
        stats = x.metric(tied, 0, ok, pair)
        self.assertTrue(stats["ties"] and stats["local"] and not stats["direction"])
        self.assertEqual(x.iou((lo, lo+79)), .5)
        self.assertEqual(x.iou((1, lo-1)), 0)
        self.assertEqual(x.rank([1, 0], [0, 0]), (.75,.75))
        self.assertEqual(x.rank([1, 2], [1, 2]), (.5,.5))

    def test_aggregate(self):
        path = x.PLAN.parents[2] / "docs/validation/xc-opportunity-20261223.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
        key = ("case", "prior", "method", "condition")
        indexed = {tuple(row[k] for k in key): row for row in rows}
        self.assertEqual(len(indexed), len(rows))
        expected = set()
        for name, case in x.cases():
            kinds = ["null", "terminal", "ancestral"]
            if "alias" in case:
                kinds.append("recent_mid")
            for prior, dl in x.P["priors_DL"].items():
                law = x.integrate(case["background"], case["mapping"], *dl)
                for method, kind in product(x.METHODS, kinds):
                    k = name, prior, method, kind
                    expected.add(k)
                    r = indexed[k]
                    self.assertEqual(int(r["c"]), int(kind == "ancestral"))
                    n, calls = int(r["n"]), int(r["calls"])
                    self.assertEqual(n, x.P["replicates"])
                    ref = indexed[name, prior, "expanded", kind]
                    self.assertEqual(calls-int(ref["calls"]), int(r["gain"])-int(r["lost"]))
                    self.assertTrue(0 <= int(r["beat_tip"]) <= calls <= n)
                    self.assertTrue(0 <= int(r["ties"]) <= calls)
                    if kind == "ancestral":
                        self.assertTrue(0 <= int(r["joint"]) <= int(r["local"]) <= calls)
                        self.assertTrue(int(r["joint"]) <= int(r["direction"]) <= calls-int(r["ties"]))
                    else:
                        self.assertEqual(r["joint"], "")
                        self.assertTrue(0 <= float(r["auc"]) <= 1 and 0 <= float(r["paired"]) <= 1)
                    if kind == "recent_mid":
                        for col in ("calls", "beat_tip", "mean_log_lr"):
                            self.assertEqual(r[col], indexed[name, prior, method, "ancestral"][col])
                        self.assertEqual(float(r["auc"]), .5)
                    if method == "weighted":
                        for col, value in [("empty", law.sets.get(frozenset(), 0)),
                                           ("inclusion", law.inclusion[tuple(case["direction"])]),
                                           ("share", law.share[tuple(case["direction"])])]:
                            self.assertEqual(r[col], format(value, ".7g"))
                    if int(r["pairs"]) == 0:
                        self.assertEqual((calls, float(r["empty"])), (0, 1.))
        self.assertEqual(expected, set(indexed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    EXE = x.pin(parser.parse_args().aioi)
    unittest.main(argv=[__file__], verbosity=2)
