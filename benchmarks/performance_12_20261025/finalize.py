#!/usr/bin/env python3
"""Run final delivery, completed-inference controls and the five-method refresh."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from setup import OUT

HERE = Path(__file__).resolve().parent
assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
subprocess.run(["git", "fetch", "origin", "main"], check=True)
remote = subprocess.check_output(["git", "rev-parse", "origin/main"], text=True).strip()
expected_file = OUT / "publication-base.json"
expected = json.loads(expected_file.read_text())["sha"] if expected_file.exists() else json.loads((OUT / "baseline.json").read_text())["base"]
(OUT / ("publication-preflight-"+str(time.time_ns())+".json")).write_text(json.dumps(dict(expected=expected, actual=remote), indent=2)+"\n")
if remote != expected:
    raise SystemExit("Remote main advanced; integrate and validate the new base before delivery")
receipt = OUT / "final-pipeline.json"
assert not receipt.exists()
rows = []
for command in ([sys.executable, HERE / "integration.py", "baseline"],
                [sys.executable, HERE / "delivery.py", "checks"],
                [sys.executable, HERE / "integration.py", "pairs"],
                [sys.executable, HERE / "inference_pairs.py"],
                [sys.executable, HERE / "delivery.py", "five"]):
    started = time.monotonic()
    result = subprocess.run(list(map(str, command)))
    rows.append(dict(command=list(map(str, command)), exit_code=result.returncode,
                     wall_seconds=time.monotonic()-started))
    receipt.write_text(json.dumps(rows, indent=2)+"\n")
    if result.returncode:
        raise SystemExit(result.returncode)
