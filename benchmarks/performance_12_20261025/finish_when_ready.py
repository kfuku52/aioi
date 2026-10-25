#!/usr/bin/env python3
"""Run the final gates after the coordinator binds a reviewed selection/source."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from setup import OUT, ROOT

HERE = Path(__file__).resolve().parent
assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
ready = OUT / "delivery-ready.json"
deadline = time.monotonic()+300
while not ready.exists():
    if time.monotonic() >= deadline:
        raise SystemExit("Selection is not ready; release execution lock without starting delivery")
    time.sleep(.5)
binding = json.loads(ready.read_text())
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(OUT / "selection.json") == binding["selection_sha256"]
assert digest(OUT / "confirmation/summary.json") == binding["confirmation_sha256"]
assert all(digest(ROOT / p) == value for p,value in binding["source_sha256"].items())
subprocess.run([sys.executable, str(HERE / "finalize.py")], check=True)
subprocess.run([sys.executable, str(HERE / "readout.py")], check=True)
