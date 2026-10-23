#!/usr/bin/env python3
import json
from pathlib import Path
import tempfile
import unittest

from edge_speed_analyze import summarize, exact_scientific
from edge_speed_followup import metric_ratio


class ReadoutTests(unittest.TestCase):
    def test_scientific_zero_signs_are_not_erased_by_json_parsing(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "record.json"
            path.write_text('{"scores":{"value":0.0}}')
            positive = exact_scientific(path)
            path.write_text('{"scores":{"value":-0.0}}')
            self.assertNotEqual(positive, exact_scientific(path))

    def test_rounded_cpu_zero_on_either_side_is_not_a_speed_ratio(self):
        self.assertIsNone(metric_ratio(0, .01))
        self.assertIsNone(metric_ratio(.01, 0))

    def test_missing_conditions_stay_in_denominator(self):
        with tempfile.TemporaryDirectory() as name:
            result = summarize(Path(name))
        self.assertEqual(result["planned_rows"], 288)
        self.assertEqual(result["statuses"]["missing"], 288)
        self.assertFalse(any(c["completed_all_conditions"] for c in result["comparisons"]))

    def test_current_version_confirmation_has_48_planned_rows(self):
        with tempfile.TemporaryDirectory() as name:
            result = summarize(Path(name), 1, "current-pair-{condition}", repetitions=2)
        self.assertEqual(result["planned_rows"], 48)
        self.assertEqual(result["statuses"]["missing"], 48)

    def test_followup_denominator_is_registered_separately(self):
        with tempfile.TemporaryDirectory() as name:
            result = summarize(Path(name), 1, "invariant2-pair-{condition}")
        self.assertEqual(result["planned_rows"], 96)
        self.assertEqual(result["statuses"]["missing"], 96)
        self.assertEqual(len(result["comparisons"]), 1)

    def test_zero_cpu_precision_and_scientific_tampering(self):
        with tempfile.TemporaryDirectory() as name:
            base = Path(name)
            cell = base / "pair-0-0"
            cell.mkdir()
            rows = []
            for rep in range(-1, 5):
                for variant in ["baseline", "candidate"]:
                    folder = cell / f"{rep}-{variant}"
                    folder.mkdir()
                    (folder / "aioi.run.json").write_text(json.dumps(dict(scores={"objective": -20}, runtime={"seconds": rep})))
                    (folder / "aioi.gene_tree.nwk").write_text("((a,b),c);\n")
                    (folder / "aioi.search.jsonl").write_text('{"evaluation":10}\n')
                    rows.append(dict(repetition=rep, variant=variant, status="success", folder=str(folder),
                                     wall_seconds=1 if variant == "baseline" else .8,
                                     cpu_seconds=0, process_peak_rss_bytes=1024))
            samples = cell / "samples.json"
            samples.write_text(json.dumps(rows))
            result = summarize(base)
            self.assertFalse(result["scientific_errors"])
            self.assertEqual(result["actual_rows"], 12)
            self.assertEqual(result["statuses"]["missing"], 276)
            self.assertEqual(result["cells"][0]["zero_cpu_rows"], 12)
            self.assertIsNone(result["cells"][0]["medians"]["cpu_seconds"])
            self.assertEqual(result["cells"][0]["medians"]["wall_seconds"], .8)
            changed = cell / "0-candidate/aioi.gene_tree.nwk"
            changed.write_text("((a,c),b);\n")
            self.assertTrue(summarize(base)["scientific_errors"])
            changed.write_text("((a,b),c);\n")
            record = cell / "0-candidate/aioi.run.json"
            record.write_text(json.dumps(dict(scores={"objective": -21})))
            self.assertTrue(summarize(base)["scientific_errors"])
            samples.write_text(json.dumps(rows + [rows[0]]))
            self.assertTrue(any(e["kind"] == "duplicate-slot" for e in summarize(base)["scientific_errors"]))


if __name__ == "__main__":
    unittest.main()
