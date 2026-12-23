"""Development contracts for simulations, event matching and the installed executable."""

import argparse
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import trees
import xc_factorial as study
import xc_factorial_summary as summary

P = study.P
EXE = None


def sequences(fasta):
    lines = fasta.splitlines()
    return dict(zip((s[1:] for s in lines[::2]), lines[1::2], strict=True))


def jc_score(fasta, nw):
    """Direct per-column pruning without pattern compression or native matrices."""
    seq = sequences(fasta)
    nodes, root = trees.parse(nw)

    def prune(i):
        n = nodes[i]
        if not n["children"]:
            return np.array([list(seq[n["label"]])]).T == np.array(list("ACGT"))
        product = np.ones((study.N, 4))
        for child in n["children"]:
            decay = math.exp(-4*nodes[child]["length"]/3)
            q = prune(child)
            product *= decay*q + (1-decay)*q.mean(axis=1, keepdims=True)
        return product

    return np.log(prune(root).mean(axis=1)).sum()


class TruthTests(unittest.TestCase):
    def test_both_resolutions_at_each_copy(self):
        h = P["H"]
        lengths = {k: .05 for k in "lrijpqabcdefgh"}
        latent = study.newick(h, lengths)
        self.assertIsNone(study.x_truth(latent, latent, 0))
        for u, copy in [("l", "abcd"), ("r", "efgh")]:
            for side in (0, 1):
                g = study.newick(study.rotate(h, u, side), lengths)
                pair = copy[2:] if side else copy[:2]+copy[3]
                sister = copy[:2] if side else copy[2]
                self.assertEqual(study.x_truth(latent, g, 1),
                                 list(map(list, [copy, copy[:3], pair, sister])))
                with self.assertRaises(AssertionError):
                    study.x_truth(latent, g, 0)
        with self.assertRaises(AssertionError):
            study.x_truth(latent, latent, 1)
        double = study.rotate(study.rotate(h, "l", 1), "r", 0)
        with self.assertRaises(AssertionError):
            study.x_truth(latent, study.newick(double, lengths), 1)

    def test_shared_starts_and_local_tracts(self):
        for rep in range(P["replicates"]):
            cells = dict(study.generate(rep))
            self.assertEqual(set(cells), set(summary.CELLS))
            self.assertEqual(len({t["start"] for t, _ in cells.values()}), 1)
            self.assertEqual(len({t["H"] for t, _ in cells.values()}), 1)
            self.assertEqual(cells[0, 1][0]["C"], cells[1, 1][0]["C"])
            for x in (0, 1):
                t0, f0 = cells[x, 0]
                t1, f1 = cells[x, 1]
                self.assertEqual(t0, dict(t1, C=None))
                self.assertEqual(study.rf(t0["G"], t0["start"]), (2, 2))
                tract = t1["C"]
                self.assertIn(tract["end"]-tract["start"]+1, P["length_choices"])
                self.assertEqual(len(tract["recipient"]), 1+rep % 2)
                clades = trees.leaf_sets(trees.parse(t1["G"]))[1].values()
                for k in ("recipient", "donor"):
                    self.assertIn(frozenset(tract[k]), clades)
                for name, old in sequences(f0).items():
                    new = sequences(f1)[name]
                    self.assertEqual(len(new), study.N)
                    self.assertFalse(set(new)-set("ACGT"))
                    changes = [i for i, (a, b) in enumerate(zip(old, new, strict=True), 1) if a != b]
                    if name in tract["recipient"]:
                        self.assertTrue(changes)
                        self.assertTrue(tract["start"] <= min(changes) <= max(changes) <= tract["end"])
                    else:
                        self.assertFalse(changes)

    def test_ancestral_copy_descends_from_one_midpoint(self):
        # Zero residual and child lengths make both inherited tips deterministic.
        rep = 1
        d, a, tract = study.tract(rep)
        lengths = {n: 0 for n in "lrijpqabcdefgh"}
        lengths["l"] = lengths["r"] = 1.
        from unittest.mock import patch
        with patch.dict(P, distance=0):
            _, copied = study.simulate(rep, P["H"], lengths, d, a, tract)
        sites = slice(tract["start"]-1, tract["end"])
        for recipient in tract["recipient"]:
            for donor in tract["donor"]:
                np.testing.assert_array_equal(copied[study.TIPS.index(recipient), sites],
                                              copied[study.TIPS.index(donor), sites])

    def test_location_requires_direction_scope_and_interval(self):
        t = dict(scope="terminal", start=5, end=12, donor=["a"], recipient=["e"])
        self.assertEqual(study.locate(t, [dict(t, start=9)]), .5)
        self.assertLess(study.locate(t, [dict(t, end=24)]), .5)
        self.assertEqual(study.locate(t, [dict(t, donor=["e"], recipient=["a"])]), 0)
        self.assertEqual(study.locate(t, [dict(t, scope="ancestral")]), 0)
        self.assertEqual(study.locate(None, [t]), 0)
        with self.assertRaises(AssertionError):
            study.locate(t, [t, t])

    def test_one_hit_limit_and_empty_ratios(self):
        self.assertEqual(study.counts("x", 2, True, 1),
                         dict(x_count=2, x_tp=1, x_fp=1, x_fn=0))
        self.assertEqual(study.counts("x", 1, False, 1)["x_fn"], 1)
        self.assertEqual(summary.ratio(0, 0), "NA")
        self.assertEqual(summary.ratio(0, 1), 0)


class NativeTests(unittest.TestCase):
    def setUp(self):
        if EXE is None:
            self.skipTest("run this script with --aioi PATH for native checks")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def test_eta_zero_matches_plain_dtl(self):
        for t, fasta in dict(study.generate(0)).values():
            (self.d/"a").write_text(fasta)
            cmd = study.command(self.d, EXE, t["G"], 0, 0)
            matched = study.invoke(cmd, self.d, {}, "evaluate")
            cmd = cmd[:cmd.index("--conversion-profile")]
            cmd[cmd.index("DTLX")] = "DTL"
            i = cmd.index("--x-rate")
            del cmd[i:i+2]
            plain = study.invoke(cmd, self.d, {}, "evaluate")
            for k in ("log_sequence", "log_reconciliation", "objective_value"):
                self.assertAlmostEqual(plain["scores"][k], matched["scores"][k], places=7)

    def test_reject_misscored_or_mislabeled_control(self):
        t, fasta = dict(study.generate(1))[1, 1]
        (self.d/"a").write_text(fasta)
        cmd = study.command(self.d, EXE, t["start"], P["eta"], P["seed"], "control")
        j = study.invoke(cmd, self.d, {}, "infer")
        study.selection(j, P["eta"], "control")
        with self.assertRaises(AssertionError):
            study.selection(j, P["eta"], "recurrent")
        j["conversion_search"]["selection_joint"] += 1
        with self.assertRaises(AssertionError):
            study.selection(j, P["eta"], "control")

    def test_two_replicate_interface_and_pruning(self):
        out = self.d/"panel"
        cmd = [sys.executable, "-B", study.__file__, "--aioi", EXE, "--directory", out,
               "--replicates", "2"]
        subprocess.run(cmd, check=True, timeout=120)
        rows, n = summary.load(out)
        self.assertEqual((n, len(rows)), (2, 32))
        for rep in range(n):
            for (x, c), (_, fasta) in study.generate(rep):
                for arm in P["arms"]:
                    r = rows[rep, x, c, arm]
                    self.assertAlmostEqual(jc_score(fasta, r["estimate"]), r["log_sequence"], places=7)
        before = study.digest(out/"results.csv")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True, timeout=30).returncode, 0)
        self.assertEqual(before, study.digest(out/"results.csv"))
        with (out/"results.csv").open("a") as f:
            f.write("bad row\n")
        with self.assertRaises(AssertionError):
            summary.load(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", required=True, type=Path)
    EXE = parser.parse_args().aioi.resolve(strict=True)
    if study.digest(EXE) != P["binary_sha256"] or not __debug__:
        parser.error("use the planned executable and enable assertions")
    unittest.main(argv=[sys.argv[0]], verbosity=2)
