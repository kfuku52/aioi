#!/usr/bin/env python3
"""Prove the dedicated recovery regression fails before the independent fix."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "benchmarks/results/performance-round2-20261023"
BUILD = BASE / "baseline-build"
OUT = BASE / "sequence-transaction-regression"

assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
OUT.mkdir(exist_ok=False)
flags = (BUILD / "CMakeFiles/aioi_core.dir/flags.make").read_text()
compiler = re.search(r"# compile CXX with (.+)", flags)[1]
options = shlex.split(re.search(r"^CXX_FLAGS = (.*)", flags, re.M)[1])
includes = shlex.split(re.search(r"^CXX_INCLUDES = (.*)", flags, re.M)[1])
link = [str(BUILD / "libaioi_core.a"), str(BUILD / "lib/libhmsbeagle.1.dylib"),
        "-Wl,-rpath," + str(BUILD / "lib")]
test = ROOT / "tests/unit/sequence_transaction_tests.cpp"
guard = BASE / "04_transition_storage/build/baseline-likelihood.o"
assert guard.is_file(), "Corrected baseline object must be built first"
rows = []
for name, objects, expected in (("original", [], 1), ("corrected", [str(guard)], 0)):
    binary = OUT / name
    command = [compiler, *options, *includes, str(test), *objects, *link, "-o", str(binary)]
    with (OUT / (name + "-compile.log")).open("w") as log:
        compiled = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    assert compiled.returncode == 0
    with (OUT / (name + ".log")).open("w") as log:
        result = subprocess.run([str(binary)], stdout=log, stderr=subprocess.STDOUT)
    rows.append(dict(variant=name, command=command, expected_exit=expected, actual_exit=result.returncode,
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        test_sha256=hashlib.sha256(test.read_bytes()).hexdigest()))
    (OUT / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(name, result.returncode, flush=True)
    assert result.returncode == expected
