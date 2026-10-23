#!/usr/bin/env python3
"""Serialize builds, tests and whole timing series, including the prior study."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "benchmarks/results/performance-round2-20261023"

if __name__ == "__main__":
    command = sys.argv[1:]
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        raise SystemExit("usage: run_serial.py COMMAND [ARG ...]")
    with (ROOT / "benchmarks/results/performance-adoption-20261022/execution.lock").open("a+") as shared:
        fcntl.flock(shared, fcntl.LOCK_EX)
        with (BASE / "execution.lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            os.environ["AIOI_ROUND2_LOCK_HELD"] = "1"
            raise SystemExit(subprocess.run(command, check=False).returncode)
