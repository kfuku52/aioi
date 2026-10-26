#!/usr/bin/env python3
"""Export compact, source-linked evidence after successful delivery and audits."""
import argparse
import collections
import statistics
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--base", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    out = a.directory.resolve()
    receipt = f.read(out / "receipt.json")
    adopted = all(g["pass_wall"] and g["pass_memory"] for g in receipt["performance_gates"])
    if adopted:
        assert receipt["status"] == "pass"
    else:
        assert receipt["status"] in ("incomplete", "rejected-performance-gate")
        if receipt["status"] == "incomplete":
            decision = f.read(out / "decision.json")
            assert decision["status"] == "rejected-performance-gate"
            assert decision["raw_receipt_sha256"] == f.sha(out / "receipt.json")
    assert all(row["exit_code"] == 0 for row in receipt["commands"])
    cli = f.read(out / "cli/summary.json")
    grouped = collections.defaultdict(list)
    for series in cli:
        grouped[series["cell"]].append(series)
    pairs = []
    for cell, series in grouped.items():
        assert len(series) == 2
        rows = [r for r in f.read(out / "cli/attempts.json") if r["cell"] == cell and r["repetition"] >= 0]
        pairs.append(dict(cell=cell, series=series,
                          combined=f"{sum(r['completed_pairs'] for r in series)}/14",
                          resources={v: {key: statistics.median([r[key] for r in rows if r["variant"] == v])
                              for key in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes")}
                              for v in ("baseline", "candidate")}))
    artifacts = {}
    for name in ("receipt.json", "release/receipt.json", "scalar/receipt.json", "cli/protocol.json",
                 "cli/attempts.json", "cli/summary.json", "cli/receipt.json", "five/protocol.json",
                 "five/results.json", "five/summary.json", "five-audit.json", "sequence-audit.json"):
        artifacts[name] = f.sha(out / name)
    tests = {}
    for name in ("release/native-tests.log", "release/reference-tests.log", "scalar/native-tests.log", "safety-tests.log"):
        text = (out / name).read_text()
        match = re.search(r"100% tests passed, 0 tests failed out of (\d+)", text)
        assert match, "Missing complete CTest success: " + name
        tests[name] = dict(passed=int(match[1]), total=int(match[1]), log_sha256=f.sha(out / name))
    f.dump(a.output, dict(status="pass" if adopted else "rejected-performance-gate", adopted=adopted, trial_base_main=a.base, version=receipt["version"],
        started_utc=receipt["started_utc"], completed_utc=receipt.get("completed_utc"),
        raw_directory=str(out), artifact_sha256=artifacts,
        source=f.read(out / "release/receipt.json")["source"],
        original_bundle=receipt["bundle"], host=f.read(out / "cli/protocol.json")["host"],
        engines=receipt["control"], cpu_plugin_inventory=receipt["cpu_plugin_inventory"],
        retained_preflight_failure=receipt.get("retained_preflight_failure"),
        collector_library_layout=receipt["collector_library_layout"],
        tests=tests, commands=receipt["commands"], safety_environment=receipt.get("safety_environment"),
        cli_receipt=f.read(out / "cli/receipt.json"), paired_cells=pairs,
        performance_gates=receipt["performance_gates"],
        five=f.read(out / "five/summary.json"), five_audit=f.read(out / "five-audit.json"),
        sequence_audit=f.read(out / "sequence-audit.json")))


if __name__ == "__main__":
    main()
