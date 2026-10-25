#!/usr/bin/env python3
"""Serialize this study with the existing local performance execution lock."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys

assets = Path(os.environ.get("AIOI_BENCH_ASSETS", "/opt/benchmark/user/repos/aioi"))
lock = assets / "benchmarks/results/performance-adoption-20261022/execution.lock"
command = sys.argv[1:]
if command[:1] == ["--"]:
    command = command[1:]
if not command:
    raise SystemExit("usage: run_serial.py COMMAND [ARG ...]")
with lock.open("a+") as owner:
    fcntl.flock(owner, fcntl.LOCK_EX)
    os.environ["AIOI_PERF12_LOCK_HELD"] = "1"
    raise SystemExit(subprocess.run(command, check=False).returncode)
