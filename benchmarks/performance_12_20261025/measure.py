#!/usr/bin/env python3
"""Fixed panels, baseline-only duration calibration, alternating paired runs."""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time

from setup import OUT, sha

def panel():
    cells = []
    def add(p, kernel, args):
        cells.append(dict(proposal=p, kernel=kernel, args=list(map(str, args))))
    for model in ("JC", "GTR+G4+I", "LG+G4+I"):
        add("p02", "sequence_kernel", ["shared", model, 128])
    for model in ("GTR+G4+I", "LG+G4+I"):
        for sites in (8, 128):
            add("p04", "sequence_kernel", ["profile", model, sites])
    for model in ("JC", "LG+G4+I"):
        add("p05", "sequence_kernel", ["transition", model, 8])
    for n in (32, 128, 512):
        for shape in ("balanced", "ladder"):
            add("p09", "kernel", ["spr", n, shape, "5"])
    for radius in (0, 1):
        add("p09", "kernel", ["spr", 32, "balanced", radius])
    for n in (16, 128, 1000):
        for shape in ("balanced", "ladder"):
            add("p10", "kernel", ["root", n, shape, "all"])
    for n in (16, 128, 1000):
        for shape in ("balanced", "ladder"):
            add("p11", "kernel", ["newick", n, shape, "no-lengths"])
    for variant in ("lengths", "long-no-lengths"):
        add("p11", "kernel", ["newick", 128, "balanced", variant])
    for n in (3, 8, 24):
        for variant in ("finite", "analytic"):
            add("p12", "kernel", ["optimizer", n, "balanced", variant])
    return cells

def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def execute(folder, name, command):
    started = time.monotonic()
    with (folder / (name + ".stdout")).open("w") as stdout, (folder / (name + ".stderr")).open("w") as stderr:
        try:
            result = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=180)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    row = dict(command=command, binary_sha256=sha(Path(command[0])), exit_code=code,
               process_wall_seconds=time.monotonic()-started)
    if code == 0:
        row["result"] = json.loads((folder / (name + ".stdout")).read_text())
    dump(folder / (name + ".json"), row)
    return row

def main():
    assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
    assert json.loads((OUT / "build.json").read_text())["status"] == "pass"
    parser = argparse.ArgumentParser()
    parser.add_argument("--series", required=True)
    parser.add_argument("--proposals", nargs="*")
    parser.add_argument("--target-seconds", type=float, default=.4)
    parser.add_argument("--max-loops", type=int, default=20000000)
    parser.add_argument("--baseline-directory", type=Path)
    parser.add_argument("--candidate-directory", type=Path)
    args = parser.parse_args()
    folder = OUT / args.series
    folder.mkdir(exist_ok=False)
    cells = [c for c in panel() if not args.proposals or c["proposal"] in args.proposals]
    for index, cell in enumerate(cells):
        cell["id"] = "%s-%02d" % (cell["proposal"], index)
        cell_folder = folder / cell["id"]
        cell_folder.mkdir()
        directories = {"baseline": args.baseline_directory or OUT / "experiments/baseline",
                       cell["proposal"]: args.candidate_directory or OUT / "experiments" / cell["proposal"]}
        binaries = {v: p / (cell["kernel"] + "-timing") for v,p in directories.items()}
        pilot = execute(cell_folder, "calibration-baseline", [str(binaries["baseline"]), *cell["args"], "1"])
        assert pilot["exit_code"] == 0, pilot
        cell["loops"] = min(args.max_loops, max(1, math.ceil(args.target_seconds / pilot["result"]["inner_seconds"])))
        cell["binaries"] = {k: dict(path=str(p), sha256=sha(p)) for k, p in binaries.items()}
    dump(folder / "plan.json", dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         driver_sha256=sha(Path(__file__)), target_inner_seconds=args.target_seconds, max_loops=args.max_loops, repetitions=7, warmup_pairs=1, cells=cells))
    summaries = []
    for cell in cells:
        print("measuring", args.series, cell["id"], cell["args"], "loops", cell["loops"], flush=True)
        sub = folder / cell["id"]
        rows = []
        for repetition in range(-1, 7):
            order = ("baseline", cell["proposal"]) if repetition%2 == 0 else (cell["proposal"], "baseline")
            for variant in order:
                binary = cell["binaries"][variant]["path"]
                row = execute(sub, "%d-%s" % (repetition, variant), [binary, *cell["args"], str(cell["loops"])])
                row.update(variant=variant, repetition=repetition)
                rows.append(row)
                dump(sub / "rows.json", rows)
        probes = {}
        for variant in ("baseline", cell["proposal"]):
            binary = Path(cell["binaries"][variant]["path"]).with_name(cell["kernel"])
            probes[variant] = execute(sub, "allocation-"+variant, [str(binary), *cell["args"], "1"])
        pairs = []
        exact = all(r["exit_code"] == 0 for r in rows) and all(r["exit_code"] == 0 for r in probes.values())
        for repetition in range(-1, 7):
            both = {r["variant"]: r.get("result") for r in rows if r["repetition"] == repetition}
            if any(v is None for v in both.values()):
                exact = False
                continue
            before, after = both["baseline"], both[cell["proposal"]]
            for field in ("correctness_fingerprint", "operations_per_loop", "result", "callbacks_per_loop"):
                exact = exact and before.get(field) == after.get(field)
            if repetition >= 0:
                pairs.append(dict(wall=after["inner_seconds"]/before["inner_seconds"],
                                  cpu=after["cpu_seconds"]/before["cpu_seconds"],
                                  before=before["inner_seconds"], after=after["inner_seconds"]))
        item = dict(cell=cell, exact=exact, pairs=pairs, probes=probes,
                    failures=[r for r in rows if r["exit_code"] != 0])
        if len(pairs) == 7:
            item.update(median_wall_ratio=statistics.median(p["wall"] for p in pairs),
                        median_cpu_ratio=statistics.median(p["cpu"] for p in pairs),
                        improving_pairs=sum(p["wall"] < 1 for p in pairs))
        summaries.append(item)
        dump(folder / "summary.json", summaries)
    print("series finished", args.series, flush=True)

if __name__ == "__main__":
    main()
