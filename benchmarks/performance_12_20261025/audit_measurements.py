#!/usr/bin/env python3
"""Audit all retained paired records and separate allocation-probe outputs."""
import collections
import json
import os
from pathlib import Path
import sys
from setup import OUT, sha

def main():
    assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
    checks = collections.Counter()
    series = sys.argv[1:]
    assert series
    for name in series:
        base = OUT / name
        plan = json.loads((base / "plan.json").read_text())
        summary = json.loads((base / "summary.json").read_text())
        assert len(summary) == len(plan["cells"])
        for item in summary:
            cell = item["cell"]
            rows = json.loads((base / cell["id"] / "rows.json").read_text())
            assert len(rows) == 16 and not item["failures"] and item["exact"]
            assert len({(r["repetition"], r["variant"]) for r in rows}) == 16
            for row in rows:
                assert row["exit_code"] == 0
                assert row["binary_sha256"] == sha(Path(row["command"][0]))
                assert row["result"]["loops"] == cell["loops"]
                checks["timed_process_records"] += 1
            probes = [item["probes"][v] for v in ("baseline", cell["proposal"])]
            assert all(p["exit_code"] == 0 and p["result"]["loops"] == 1 for p in probes)
            assert all(p["binary_sha256"] == sha(Path(p["command"][0])) for p in probes)
            a,b = [p["result"] for p in probes]
            for field in ("correctness_fingerprint", "input_sha256", "operations_per_loop", "callbacks_per_loop", "result", "output_bytes"):
                assert a.get(field) == b.get(field), (name, cell["id"], field)
            checks["exact_allocation_probe_pairs"] += 1
            checks["complete_cells"] += 1
    result = dict(status="pass", series=series, checks=dict(checks), driver_sha256=sha(Path(__file__)))
    output = OUT / ("measurement-audit-" + "-".join(series) + ".json")
    assert not output.exists()
    output.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result), flush=True)

if __name__ == "__main__":
    main()
