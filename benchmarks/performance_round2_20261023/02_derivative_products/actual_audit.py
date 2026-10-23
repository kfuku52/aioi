#!/usr/bin/env python3
"""Reproduce and inventory the rejected production-method equivalence result."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks/results/performance-round2-20261023/02_derivative_products"
assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
WORK = OUT / "actual-post-audit"
WORK.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for relative, value in json.loads((OUT / "source-hashes.json").read_text()).items():
    assert sha(ROOT / relative) == value
inventories = {}
for variant in ("baseline", "candidate"):
    command = json.loads((OUT / (variant + "-verification-command.json")).read_text())
    original = Path(command[-1])
    command[-1] = str(WORK / original.name)
    with (WORK / (variant + ".log")).open("w") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    assert result.returncode == 0
    assert Path(command[-1]).read_bytes() == original.read_bytes()
    inventories[variant] = dict(binary_sha256=sha(Path(command[0])),
        transcript_sha256=sha(original), repeated_local_checks_exit=result.returncode)
left, right = [(OUT / (name + "-actual-bits.jsonl")).read_text().splitlines()
               for name in ("baseline", "candidate")]
differences = [i + 1 for i, (a, b) in enumerate(zip(left, right)) if a != b]
reported = json.loads((OUT / "actual-equivalence.json").read_text())
assert len(left) == len(right) == 879
assert reported["status"] == "failed" and differences[0] == reported["first_difference"]["record"] == 434
a, b = (json.loads(rows[433]) for rows in (left, right))
assert a["length_bits"] == b["length_bits"] == 1 and a["case"] == b["case"]
assert a["values"][0] == b["values"][0]
assert [abs(a["values"][i] - b["values"][i]) for i in (1, 2)] == [8, 34]
result = dict(status="pass-audit-of-rejection", candidate_equivalence="failed",
    records_per_variant=879, mismatching_records=len(differences), first_difference=434,
    gradient_hessian_ulp_differences=[8, 34], completed_timed_pairs=0,
    registered_unrun_timed_pairs=42, inventories=inventories,
    artifact_sha256={str(p.relative_to(ROOT)): sha(p) for p in
        [OUT / "actual-equivalence.json", OUT / "source-hashes.json", OUT / "verdict.json"]})
(OUT / "actual-audit.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
