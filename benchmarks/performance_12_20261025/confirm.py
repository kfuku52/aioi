#!/usr/bin/env python3
"""Audit the initial series, then confirm promising candidates at longer duration."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
commands = [
    [sys.executable, HERE / "audit_measurements.py", "initial"],
    [sys.executable, HERE / "measure.py", "--series", "confirmation", "--proposals", "p02", "p09", "p10", "p11", "p12", "--target-seconds", "1.0"],
    [sys.executable, HERE / "audit_measurements.py", "initial", "confirmation"],
]
for command in commands:
    subprocess.run(list(map(str, command)), check=True)
