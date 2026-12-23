"""Compact controls and optional paired study verification and readout."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trees
import xc_calibrate as s
from xc_factorial_tests import jc_score

P = s.P
EXE = None


class Controls(unittest.TestCase):
    def test_crossed_controls(self):
        seen = set()
        for part in range(3):
            for i in range(64):
                cells = dict(s.generate(part, i))
                self.assertEqual(list(cells), s.CELLS)
                (dna, mapping), t = cells[0, 0]
                self.assertNotIn(s.sha(dna), seen)
                seen.add(s.sha(dna))
                self.assertEqual(sorted(Counter(mapping.values()).values()),
                                 [1, 1, 2, 2, 2] if i & 1 else [2]*5)
                self.assertEqual(t["G"], t["H"])
                self.assertIsNone(t["X"])
                self.assertIsNone(t["C"])
                # Verify the two surviving copies against the species tree
                # by restricting its clades separately to each copy.
                species = s.summary(P["species"])[1]
                h = trees.parse(t["H"])
                leaves, clades = trees.leaf_sets(h)
                for child in h[0][0]["children"]:
                    tips = clades[child]
                    labels = set(map(mapping.get, tips))
                    self.assertEqual(len(tips), len(labels))
                    self.assertEqual({a & labels for a in species if 1 < len(a & labels) < len(labels)},
                                     {frozenset(map(mapping.get, a)) for a in clades.values()
                                      if a < tips and len(a) > 1})
                truth = cells[1, 0][1]
                u, a, b, rest = map(set, truth["X"])
                self.assertEqual(u, a | b)
                self.assertEqual(rest, u-b)
                self.assertIn(u, clades.values())
                self.assertEqual(len(u), len(leaves)//2)
                old, new = (s.summary(truth[k])[1] for k in ("H", "G"))
                self.assertEqual(old-new, {frozenset(a)})
                self.assertEqual(new-old, {frozenset(b)})
                for x in (0, 1):
                    (before, m), t0 = cells[x, 0]
                    (after, m1), t1 = cells[x, 1]
                    self.assertEqual(m, mapping)
                    self.assertEqual(m1, mapping)
                    self.assertEqual(t0, dict(t1, C=None))
                    c = t1["C"]
                    self.assertEqual(c, cells[0, 1][1]["C"])
                    self.assertEqual(c["scope"], "ancestral" if i & 2 else "terminal")
                    self.assertIn(c["end"]-c["start"]+1, P["short" if i & 4 else "long"])
                    self.assertEqual(t1["distance"], P["distances"][int(bool(i & 8))])
                    d, r = c["donor"], c["recipient"]
                    self.assertFalse(set(d) & set(r))
                    if i & 2:
                        self.assertEqual(sorted(map(len, (d, r))), [1, 2] if i & 1 else [2, 2])
                        self.assertEqual(set(map(mapping.get, d+r)), set("AB"))
                    else:
                        self.assertEqual(mapping[d[0]], mapping[r[0]])
                    for tip in before:
                        lo, hi = (c["start"]-1, c["end"]) if tip in r else (0, 0)
                        self.assertEqual(len(after[tip]), s.N)
                        self.assertEqual(before[tip][:lo]+before[tip][hi:], after[tip][:lo]+after[tip][hi:])

    def test_inheritance_after_loss(self):
        lengths = {k: ([1, 1] if k == "lr" else [0, 0]) for k in P["lengths"]}
        with patch.dict(P, lengths=lengths, distances=[0, 0]):
            for i in (2, 3):
                (seq, _), t = dict(s.generate(3, i))[1, 1]
                c = t["C"]
                self.assertEqual(len({seq[n][c["start"]-1:c["end"]]
                                      for n in c["donor"]+c["recipient"]}), 1)

    def test_localization_and_multiplicity(self):
        _, t = dict(s.generate(3, 3))[1, 1]
        c, x = t["C"], t["X"]
        wrong = [x[0], x[2], x[1], x[3]]
        reverse = dict(c, donor=c["recipient"], recipient=c["donor"])
        p = dict(tree=t["G"], x_calls=[wrong], c_calls=[reverse], px=.5, pc=.5)
        v = s.metrics(t, p)
        self.assertEqual([v[k] for k in ("pos_tp", "x_fp", "x_fn", "c_fp", "site_tp")], [1, 1, 1, 1, 0])
        half = dict(c, end=(c["start"]+c["end"]-1)//2)
        v = s.metrics(t, dict(p, x_calls=[x, x], c_calls=[half]))
        self.assertEqual((v["x_tp"], v["x_fp"], v["c_tp"], v["iou"]), (1, 1, 1, .5))
        self.assertEqual(v["site_tp"], v["site_fn"])
        with self.assertRaises(AssertionError):
            s.metrics(t, dict(p, c_calls=[c, c]))
        with self.assertRaises(ValueError):
            s.signature(t["G"], t["G"])

    def test_conditional_likelihoods(self):
        def row(z, rec):
            profiles = [dict(status="ok", ancestry="expanded", terminal_pairs=2,
                             start_probability=1-.5**(1/s.N), mean_length=m, distance=d,
                             log_likelihood_ratio=math.log(z), probability_no_c=.5/z)
                        for m, d in s.GRID]
            return dict(seq=-3000, rec=rec, profiles=profiles)
        rows = [row(.75, [-8, -5, -4, -3]), row(3, [-7, -7, -6, -6])]
        q, l = s.surface(rows)
        np.testing.assert_allclose(np.exp(q).sum(0), 1)
        np.testing.assert_allclose(np.exp(l[:, 1]+3000), [.5, 5])
        np.testing.assert_allclose(np.exp(s.evidence(q, l, 0)+3000), [.75, 3] @ np.exp(q))
        np.testing.assert_allclose(np.exp(s.evidence(q, l, 1)+3000), np.exp(q[:, 2]) @ np.exp(l+3000))
        # A component-specific multiplier of all reconciliation scores
        # must not change any conditional estimate.
        for r in rows:
            r["rec"][1] -= 2000
        np.testing.assert_allclose(q, s.surface(rows)[0])
        rows[0]["profiles"][1]["probability_no_c"] = .5
        with self.assertRaises(AssertionError):
            s.surface(rows)
        with self.assertRaises(AssertionError):
            s.posterior(q[0], np.array([1., -1., 0., 1.]))

    def test_regularized_training(self):
        center = [.5, .5]
        np.testing.assert_allclose(s.fit([[0, 0]]*8, center), center)
        np.testing.assert_allclose(s.fit([[0, -2000]]*8, center), [10/12, 2/12])
        with self.assertRaises(ValueError):
            s.fit([], center)
        with self.assertRaises(ValueError):
            s.fit([[0]], center)
        with self.assertRaises(AssertionError):
            s.evidence(None, None, 2)


class NativeControls(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def test_eta_zero_and_three_tip_kernel(self):
        dna = dict(a="ACGT"*96, b="AGGT"*96, c="TCGT"*96)
        cli = s.Native(self.path, EXE, dna, dict(a="A", b="A", c="B"))
        trees3 = list(s.neighbors("((a:.05,b:.06):.01,c:.08);"))
        zero = [cli.call(t, 0, decode=True) for t in trees3]
        self.assertTrue(all(j["model"]["dtl_parameters"]["transfer"] == .01 for j in zero))
        self.assertFalse(s.native_events(zero[0]["outputs"]["reconciliation_document"])["X"])
        cmd = cli.cmd.copy()
        cmd[cmd.index("DTLX")] = "DTL"
        j = cmd.index("--x-rate")
        del cmd[j:j+2]
        plain = s.f.invoke(cmd, self.path, {}, "evaluate")
        self.assertAlmostEqual(plain["scores"]["log_reconciliation"],
                               zero[-1]["scores"]["log_reconciliation"], places=8)
        r = np.exp([v["scores"]["log_reconciliation"] for v in zero])
        row = s.evaluate(cli, trees3[0])
        np.testing.assert_allclose(np.exp(row["rec"]), (1-s.E)*r[0]+s.E*.5*sum(r[1:]), rtol=1e-9)
        q, l = s.surface([row])
        pred = s.predict(cli, [row], q, l, s.BASE_X, s.BASE_C)
        self.assertAlmostEqual(pred["px"], 1-.8*r[0]/math.exp(row["rec"][2]))
        zero[0]["scores"]["objective_value"] += 1
        with self.assertRaises(AssertionError):
            s.check(zero[0], 0)

    def test_observed_candidates_and_native_replay(self):
        for i, cell in [(0, (0, 0)), (3, (1, 1))]:
            (dna, mapping), t = dict(s.generate(3, i))[cell]
            cli = s.Native(self.path, EXE, dna, mapping)
            self.assertEqual(cli.start, trees.nj_start(dna, P["nj_seed"]))
            rows = s.candidates(cli)
            q, l = s.surface(rows)
            base = s.predict(cli, rows, q, l, s.BASE_X, s.BASE_C)
            self.assertEqual(base["winner"], 0)
            self.assertAlmostEqual(base["pc"], 1-rows[0]["profiles"][0]["probability_no_c"])
            fa = (self.path/"a").read_text()
            for j, row in enumerate(rows):
                self.assertAlmostEqual(row["seq"], jc_score(fa, row["tree"]), places=7)
                self.assertAlmostEqual(s.mix(l, s.BASE_C)[j]-row["seq"],
                                       row["profiles"][0]["log_likelihood_ratio"], places=7)
            if i == 3:
                # Separate known-tree feasibility control. Never a proposal.
                profile = cli.call(t["H"], grid=s.GRID[0])["recurrent_conversion_profile"]
                self.assertGreater(profile["added_pairs"], 0)

    def test_no_overlap_returns_prior_occurrence(self):
        dna = dict(a="AN"*192, b="NT"*192, c="ACGT"*96)
        cli = s.Native(self.path, EXE, dna, dict(a="A", b="A", c="B"))
        row = s.evaluate(cli, "((a:.05,b:.06):.01,c:.08);")
        q, l = s.surface([row])
        np.testing.assert_allclose(l-row["seq"], 0, atol=1e-9)
        wc = np.array([.1, .2, .3, .2, .2])
        v = s.predict(cli, [row], q, l, s.BASE_X, wc)
        self.assertAlmostEqual(v["pc"], .9)
        self.assertEqual(v["c_calls"], [])
        row["profiles"][2]["ancestry"] = "lca"
        with self.assertRaises(AssertionError):
            s.surface([row])

    def test_malformed_run_rejected(self):
        path = self.path/"runs.jsonl"
        for data, error in [("", KeyError), ('{"key":[0]}\n'*2, AssertionError)]:
            path.write_text(data)
            m = dict(repeat=False, exe=P["binary_sha256"], plan=s.f.digest(s.PLAN),
                     driver=s.f.digest(Path(s.__file__)), results=s.f.digest(path))
            (self.path/"manifest.json").write_text(json.dumps(m))
            with self.assertRaises(error):
                verify(self.path, False)
            path.write_text(data+"bad")
            with self.assertRaises(AssertionError):
                verify(self.path, False)

    def test_wrong_binary_fails_before_output(self):
        d = self.path/"results"
        rc = subprocess.run([sys.executable, "-B", s.__file__, "--aioi", __file__,
                             "--directory", d], capture_output=True, timeout=15)
        self.assertNotEqual(rc.returncode, 0)
        self.assertFalse(d.exists())


def verify(directory, repeat):
    m = json.loads((directory/"manifest.json").read_text())
    assert m["repeat"] is repeat and m["exe"] == P["binary_sha256"]
    assert m["plan"] == s.f.digest(s.PLAN) and m["driver"] == s.f.digest(Path(s.__file__))
    path = directory/"runs.jsonl"
    assert m["results"] == s.f.digest(path)
    records = [json.loads(r) for r in path.read_text().splitlines()]
    by_key = {tuple(r["key"]): r for r in records}
    assert len(by_key) == len(records)
    seen = set()
    for part, n in enumerate(P["partitions"].values()):
        data = []
        ids = P["repeat"] if repeat and part == 2 else range(n)
        for i in ids:
            cells = dict(s.generate(part, i))
            for x, c in s.CELLS if part == 2 else [divmod(i//16, 2)]:
                key = part, i, x, c
                seen.add(key)
                r = by_key[key]
                obs, truth = cells[x, c]
                assert r["input"] == s.sha(obs) and "error" not in r
                assert r["candidates"] == 2*len(obs[0])-3
                assert [v[0] for v in r["searches"]] == ["no-improving-tested-move",
                                                         "no-improving-conversion-nni"]
                assert all(0 < rounds <= P["rounds"] for _, rounds in r["searches"])
                phases = ["all", "fixed"]+(["profile"]*4+["eta"]*3)*r["candidates"]
                if part == 2:
                    phases += ["decode"]*4
                for phase, (name, wall, rss, ev) in zip(phases, r["cost"], strict=True):
                    assert phase == name and wall > 0 and rss > 0 and 0 < ev <= P["evaluations"]
                if part < 2:
                    data.append(r["evidence"])
                    continue
                assert r["truth"] == truth and r["arms"].keys() == P["arms"].keys()
                for arm, v in r["arms"].items():
                    assert 0 <= v["winner"] < r["candidates"] and 0 <= v["px"] <= 1 and 0 <= v["pc"] <= 1
                    if not P["arms"][arm][0]:
                        assert v["eta"] == .2
                    if not P["arms"][arm][1]:
                        assert v["params"] == s.GRID[0]
                    assert s.metrics(truth, v).items() <= v.items()
                    assert not v["c_calls"] or v["pc"] >= P["occurrence_cut"]
                    assert v["x_tp"] <= v["pos_tp"]
                assert r["arms"]["base"]["winner"] == 0
        if part < 2:
            center = [.25]*4 if part == 0 else [.5]+[.125]*4
            np.testing.assert_array_equal(s.fit(data, center), m["weights"][part])
    assert seen == set(by_key)
    return m, by_key


def stable(r):
    return dict(r, cost=[(k, ev) for k, _, _, ev in r["cost"]])


def resources(rows):
    for part in range(3):
        group = [r for r in rows.values() if r["key"][0] == part]
        phases = [v for r in group for v in r["cost"]]
        print("partition, inputs, candidates, max rounds", part, len(group),
              sum(r["candidates"] for r in group), np.max([[z[1] for z in r["searches"]] for r in group], 0))
        for name in ("all", "fixed", "profile", "eta", "decode", "total"):
            subset = [v for v in phases if name in ("total", v[0])]
            if subset:
                _, wall, rss, ev = zip(*subset)
                print(name, "calls, seconds, median ms, peak MiB, evals, max evals",
                      len(wall), round(sum(wall), 3), round(1000*np.median(wall), 3),
                      round(max(rss)/2**20, 3), sum(ev), max(ev))
        if part == 2:
            for j, arm in enumerate(P["arms"]):
                dec = [r["cost"][-4+j] for r in group]
                print(arm, "decode median ms, peak MiB",
                      round(np.median([v[1] for v in dec])*1000, 3), max(v[2] for v in dec)/2**20)


def ratio(a, b):
    return a/b if b else "NA"


def aggregate(group):
    def total(k):
        return sum(r[k] for r in group)

    n = len(group)
    row = dict(n=n, **{k: total(k)/n for k in ("rf", "rooted_rf", "eta", "px", "xb", "pc", "cb")})
    for name in ("x", "pos", "c", "site"):
        tp, fp, fn = [total(name+"_"+k) for k in ("tp", "fp", "fn")]
        vals = dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn))
        row.update({name+"_"+k: v for k, v in vals.items()})
    for name in ("x", "c"):
        row[name+"_any"] = sum(r[name+"_count"] > 0 for r in group)
    row["iou"] = ratio(total("iou"), total("c_tp")+total("c_fn"))
    row["added"] = sum(r["added"] > 0 for r in group)
    row["duration"], row["distance"] = np.mean([r["params"] for r in group], axis=0).tolist()
    return row


def subset(i):
    return ["all", "loss" if i & 1 else "retained", "ancestral" if i & 2 else "terminal",
            "short" if i & 4 else "long", "far" if i & 8 else "near"]


def select(rows, arm, group="all", cell=None):
    return [r["arms"][arm] for (part, i, x, c), r in rows.items()
            if part == 2 and group in subset(i) and (cell is None or (x, c) == cell)]


def tabulate(rows):
    for scope in ("all", "loss", "retained", "short", "long", "near", "far", "terminal", "ancestral"):
        for x, c in s.CELLS:
            if not c and scope not in ("all", "loss", "retained"):
                continue
            for arm in P["arms"]:
                vals = aggregate(select(rows, arm, scope, (x, c)))
                yield dict(x=x, c=c, arm=arm, group=scope,
                           **{k: round(v, 5) if isinstance(v, float) else v for k, v in vals.items()})


def gates(rows):
    n = P["partitions"]["test"]
    rng = np.random.default_rng(P["bootstrap_seed"])
    draws = np.hstack([rng.choice(np.arange(i, n, 16), (P["bootstrap"], n//16)) for i in range(16)])
    for arm in P["arms"]:
        if arm == "base":
            continue
        failures = []
        for k in ("x_fp", "x_tp", "xb", "cb", "rf", "rooted_rf", "c_tp", "c_fp"):
            def change(i, x, c):
                d = rows[2, i, x, c]["arms"]
                return d[arm][k]-d["base"][k]

            values = np.array([[change(i, x, c) for x, c in s.CELLS] for i in range(n)])
            if k in ("x_fp", "x_tp"):
                values = values[:, :2] if k == "x_fp" else values[:, 2:]
            if k in ("c_tp", "c_fp"):
                values = values[:, 1::2] if k == "c_tp" else values[:, ::2]
            delta = values.mean(1)
            lo, hi = np.percentile(delta[draws].mean(1), [2.5, 97.5])
            print(arm, k, "mean, interval, lower/tied/higher backgrounds",
                  *[round(float(v), 6) for v in (delta.mean(), lo, hi)],
                  sum(delta < 0), sum(delta == 0), sum(delta > 0))
            if (k in ("x_fp", "xb", "cb") and hi >= 0) or (k == "x_tp" and lo <= 0):
                failures.append(k)
        for label in ("all", "short", "far", "loss"):
            base, new = [aggregate(select(rows, a, label)) for a in ("base", arm)]
            for k in base:
                if k in ("rf", "rooted_rf") and new[k] > base[k]:
                    failures.append((label, k))
                if k.endswith(("_precision", "_recall")) and ("NA" in (new[k], base[k]) or new[k] < base[k]):
                    failures.append((label, k))
        print(arm, "failed gates", failures)


def audit(full, repeat, output):
    m, rows = verify(full, False)
    other, sample = verify(repeat, True)
    assert m["weights"] == other["weights"]
    for key, r in sample.items():
        assert stable(r) == stable(rows[key]), key
    for info, results in [(m, rows), (other, sample)]:
        print(info)
        resources(results)
    for arm in P["arms"]:
        print(arm, aggregate(select(rows, arm)))
        for mask in (0, 3, 12):
            pairs = [(r["arms"][arm], r["truth"]) for (p, i, _, c), r in rows.items()
                     if p == 2 and c and i & mask == mask]
            print(arm, "positive mask", mask, aggregate([v for v, t in pairs]))
            errors = [np.abs(np.array(v["params"])-[t["C"]["end"]-t["C"]["start"]+1, t["distance"]])
                      for v, t in pairs]
            print("duration and distance MAE", np.mean(errors, axis=0))
    gates(rows)
    cells = list(tabulate(rows))
    with output.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=cells[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--audit", nargs=3, type=Path, metavar=("FULL", "REPEAT", "CSV"))
    args = parser.parse_args()
    EXE = args.aioi.resolve(strict=True)
    if not __debug__ or s.f.digest(EXE) != P["binary_sha256"]:
        parser.error("Require assertions and planned executable")
    tests = unittest.main(argv=[sys.argv[0]], exit=False, verbosity=2)
    if not tests.result.wasSuccessful():
        raise SystemExit(1)
    if args.audit:
        audit(*args.audit)
