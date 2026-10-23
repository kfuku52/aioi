#!/usr/bin/env python3
"""Run the selected integration gates serially, preserving every command/result."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "benchmarks/results/performance-round2-20261023"


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    assert sys.version_info >= (3, 12), "Use the bundled development Python"
    receipt = OUT / "final-pipeline.json"
    assert not receipt.exists(), "Preserve previous integration attempts"
    binary = OUT / "final-working-release/aioi"
    commands = [
        [sys.executable, str(HERE / "final_validation.py"), "working", "release"],
        [sys.executable, str(HERE / "final_validation.py"), "clean", "release"],
        [sys.executable, str(HERE / "final_validation.py"), "working", "sanitize"],
        [sys.executable, str(HERE / "integrated.py"), "pairs", "--aioi", str(binary)],
        [sys.executable, str(HERE / "integrated.py"), "five", "--aioi", str(binary)],
        [sys.executable, str(HERE / "audit.py")],
    ]
    rows = []
    for index, command in enumerate(commands):
        print("integration gate", index + 1, command, flush=True)
        start = time.monotonic()
        result = subprocess.run(command)
        rows.append(dict(command=command, exit_code=result.returncode,
                         wall_seconds=time.monotonic() - start))
        if index == 3 and not result.returncode:
            pair_directory = OUT / "integrated-pairs-initial"
            samples = json.loads((pair_directory / "samples.json").read_text())
            summaries = json.loads((pair_directory / "summary.json").read_text())
            rows[-1]["paired_gate_pass"] = (
                len(samples) == 64 and all(row["status"] == "success" for row in samples)
                and len(summaries) == 4
                and all(len(row["paired_wall_ratios"]) == 7
                        and not row["scientific_differences"]
                        and row["median_paired_wall_ratio"] <= 1.03 for row in summaries))
        receipt.write_text(json.dumps(dict(
            status="pass" if len(rows) == len(commands) and not result.returncode else "incomplete",
            commands=rows), indent=2) + "\n")
        if result.returncode:
            raise SystemExit(result.returncode)
        if rows[-1].get("paired_gate_pass") is False:
            raise SystemExit("Integrated pair gate requires investigation; original results preserved")


if __name__ == "__main__":
    main()
