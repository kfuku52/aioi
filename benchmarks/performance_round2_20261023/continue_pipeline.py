#!/usr/bin/env python3
"""Replay the historical reference-path failure, then continue integrated gates."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "benchmarks/results/performance-round2-20261023"
CMAKE = ROOT / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1"
    assert sys.version_info >= (3, 12)
    receipt = OUT / "continued-pipeline.json"
    assert not receipt.exists(), "Preserve prior continuation"
    original = json.loads((OUT / "final-clean-release.json").read_text())
    assert [row["exit_code"] for row in original["commands"]] == [0, 0, 8]
    log = (OUT / "final-clean-release-ctest.log").read_text()
    assert "1 tests failed out of 58" in log
    assert "52 - msc_eta_independent_reference (Failed)" in log
    assert "FileNotFoundError" in log and "build-local-msc/aioi" in log
    source = OUT / "final-clean-source"
    binary = OUT / "final-clean-release/aioi"
    frozen = json.loads((OUT / "final-clean-source.json").read_text())
    assert all(sha(source / path) == value for path, value in frozen.items())
    alias = source / "build-local-msc/aioi"
    assert not alias.exists() and not alias.is_symlink()
    alias.parent.mkdir()
    alias.symlink_to(binary)
    command = [str(CMAKE.with_name("ctest")), "--test-dir", str(binary.parent),
               "--output-on-failure", "-R", "^msc_eta_independent_reference$"]
    env = dict(os.environ, PYTHONPATH=str(ROOT / ".bench-deps/dtlx-python") + ":" + str(ROOT / ".bench-deps/python"))
    start = time.monotonic()
    with (OUT / "clean-reference-path-replay.log").open("w") as replay_log:
        result = subprocess.run(command, env=env, stdout=replay_log, stderr=subprocess.STDOUT)
    workaround = dict(
        status="pass" if not result.returncode else "fail", command=command,
        exit_code=result.returncode, wall_seconds=time.monotonic() - start,
        original_failure_receipt_sha256=sha(OUT / "final-clean-release.json"),
        source_files_unchanged=all(sha(source / path) == value for path, value in frozen.items()),
        alias=str(alias), alias_target=str(alias.resolve()), binary_sha256=sha(binary),
        original_passed_unique_tests=57, replayed_unique_tests=1,
        reason="Historical HEAD fixture hardcodes ROOT/build-local-msc/aioi despite an explicit --executable argument.",
        removal="Remove the isolated alias when the existing uncommitted fixture fix uses the explicit executable for replay. The fixture fix is outside this commit.")
    dump(OUT / "clean-reference-path-replay.json", workaround)
    print("historical reference-path replay", result.returncode, flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    assert workaround["source_files_unchanged"] and alias.resolve() == binary.resolve()
    binary_hash = sha(binary)
    commands = [
        [sys.executable, str(HERE / "final_validation.py"), "working", "sanitize"],
        [sys.executable, str(HERE / "integrated.py"), "pairs", "--aioi", str(OUT / "final-working-release/aioi")],
        [sys.executable, str(HERE / "integrated.py"), "five", "--aioi", str(OUT / "final-working-release/aioi")],
        [sys.executable, str(HERE / "audit.py")],
    ]
    rows = []
    for index, command in enumerate(commands):
        print("continued gate", index + 1, command, flush=True)
        start = time.monotonic()
        result = subprocess.run(command, env=env)
        rows.append(dict(command=command, exit_code=result.returncode, wall_seconds=time.monotonic() - start))
        if index == 1 and not result.returncode:
            directory = OUT / "integrated-pairs-initial"
            samples = json.loads((directory / "samples.json").read_text())
            summaries = json.loads((directory / "summary.json").read_text())
            rows[-1]["paired_gate_pass"] = (len(samples) == 64
                and all(row["status"] == "success" for row in samples)
                and len(summaries) == 4
                and all(len(row["paired_wall_ratios"]) == 7 and not row["scientific_differences"]
                        and row["median_paired_wall_ratio"] <= 1.03 for row in summaries))
        dump(receipt, dict(status="pass" if len(rows) == len(commands) and not result.returncode else "incomplete", commands=rows))
        if result.returncode:
            raise SystemExit(result.returncode)
        if rows[-1].get("paired_gate_pass") is False:
            raise SystemExit("Integrated pair gate requires investigation; original results preserved")
    assert sha(binary) == binary_hash


if __name__ == "__main__":
    main()
