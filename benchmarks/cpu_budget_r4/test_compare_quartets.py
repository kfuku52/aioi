import tempfile
import unittest
from pathlib import Path

from compare_quartets import count_changes


class QuartetChangesTest(unittest.TestCase):
    def test_weighted_subtrees_and_rerooting(self):
        a, b, c, d = "a", "(b1,b2)", "(c1,(c2,c3))", "((d1,d2),(d3,d4))"
        # The shared subtrees have sizes 1, 2, 3 and 4. Exactly 24 quartets
        # can distinguish the three resolutions. The other 186 always agree.
        with tempfile.TemporaryDirectory() as work:
            paths = []
            for i, shape in enumerate([f"(({a},{b}),({c},{d}));",
                                       f"(({a},{c}),({b},{d}));",
                                       f"(({a},{d}),({b},{c}));",
                                       f"({d},{c},({b},{a}));"]):
                path = Path(work) / f"{i}.nwk"
                path.write_text(shape)
                paths.append(path)
            expected = [
                (1, 0, 24, 0, 0),
                (0, 1, 0, 24, 0),
                (1, 2, 0, 0, 24),
                (0, 3, 0, 0, 0),
            ]
            for control, candidate, corrected, lost, switched in expected:
                with self.subTest(control=control, candidate=candidate):
                    counts = count_changes(paths[0], paths[control], paths[candidate])
                    self.assertEqual(counts["total"], 210)
                    self.assertEqual(counts["corrected"], corrected)
                    self.assertEqual(counts["lost"], lost)
                    self.assertEqual(counts["both_wrong_switched"], switched)
                    self.assertEqual(counts["candidate_errors"] - counts["control_errors"],
                                     lost - corrected)

    def test_three_resolutions_in_one_comparison(self):
        # Of 70 quartets, 21 change between the two incorrect resolutions.
        # Another 21 remain incorrect with the same resolution.
        with tempfile.TemporaryDirectory() as work:
            paths = []
            for i, tree in enumerate([
                "(((a,b),(c,d)),((e,f),(g,h)));",
                "(((a,c),(f,h)),((b,d),(e,g)));",
                "(((a,d),(f,h)),((b,c),(e,g)));",
            ]):
                path = Path(work) / f"{i}.nwk"
                path.write_text(tree)
                paths.append(path)
            result = count_changes(*paths)
            self.assertEqual(result["total"], 70)
            self.assertEqual(result["control_errors"], 50)
            self.assertEqual(result["candidate_errors"], 50)
            self.assertEqual(result["corrected"], 8)
            self.assertEqual(result["lost"], 8)
            self.assertEqual(result["both_wrong_switched"], 21)
            self.assertEqual(result["candidate_control_distance"], 37)


if __name__ == "__main__":
    unittest.main()
