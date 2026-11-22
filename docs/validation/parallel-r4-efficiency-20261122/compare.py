"""Compare two threaded R4 executables at one and four workers on identical fits."""
import argparse
import filecmp
import gzip
import json
from pathlib import Path
import platform
import sys

BENCHMARKS = Path(__file__).resolve().parents[3] / "benchmarks" / "cpu_budget_r4"
sys.path.insert(0, str(BENCHMARKS))
from branch_site_scaling import execute
from run import MODELS, digest, generate
from thread_scaling import SPECIES

CONTROL = Path(__file__).resolve().parents[1] / "branch-site-rescore-20261122" / "measurements.json.gz"
COUNTERS = ("fused_root_calls", "parallel_edge_profiles", "parallel_lu_tiles", "parallel_matrix_owners",
            "copied_matrices", "reused_tip_rows")
PHASES = ("edge_outside", "dtl_dense_solve", "verification_scoring", "native_prepare")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path, required=True)
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--sizes", nargs="+", type=int, choices=tuple(SPECIES), default=[10000, 1000, 128])
    p.add_argument("--eight", action="store_true", help="Run an additional four/eight-worker crossover on the candidate")
    args = p.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=False)
    programs = {"old": args.previous.resolve(), "new": args.candidate.resolve()}
    reference = json.loads(gzip.decompress(CONTROL.read_bytes()))
    archived = {(r["tips"], r["model"]): r for r in reference["rows"] if r["arm"] == "serial"}
    data = dict(rows=[], binaries={k: digest(v) for k, v in programs.items()},
                host=platform.platform(), reference_sha256=digest(CONTROL))
    for label in programs:
        (out / label).mkdir()
    for tips in args.sizes:
        files = {dt: generate(out / "inputs" / f"{dt}-{tips}", SPECIES[tips], tips, dt) for dt in MODELS}
        hashes = {dt: {name: digest(path) for name,path in inputs.items()} for dt,inputs in files.items()}
        # One serial reference per executable, then four-worker pairs in both orders.
        design = [[("old", 4), ("new", 4)], [("new", 4), ("old", 4)], [("old", 1), ("new", 1)]]
        if tips == 128:
            design = [[("old", 4), ("new", 4)]]
        if args.eight:
            design = [[("new", 4), ("new", 8)]]
            if tips == 1000:
                design.append(list(reversed(design[0])))
        for repetition, pairs in enumerate(design, 1):
            for dt in MODELS:
                for program, workers in pairs if dt == "dna" else reversed(pairs):
                    arm = {1: "serial", 4: "site", 8: "eight"}[workers]
                    row = execute(programs[program], arm, repetition, tips, dt,
                                  files[dt], hashes[dt], out / program, workers=workers)
                    row["program"] = program
                    run = out / program / f"{dt}-{tips}-{repetition}-{arm}"
                    baseline = archived[tips, row["model"]]
                    row["match"] = (row["verified"] and row["inputs"] == baseline["inputs"]
                                    and row["hashes"] == baseline["hashes"]
                                    and row["branch_trace_sha256"] == baseline["branch_trace_sha256"]
                                    and row["branch_trace_bytes"] == baseline["branch_trace_bytes"])
                    if row["verified"]:
                        timing = json.loads((run / "timing.json").read_text())
                        row["work"] = {name: timing.get(name, 0) for name in COUNTERS}
                        row["phases"].update({k: timing["phases"][k]["inclusive_seconds"] for k in PHASES})
                    data["rows"].append(row)
                    (out / "measurements.json").write_text(json.dumps(data, indent=2) + "\n")
                    print(tips, dt, repetition, program, workers, row["exit"], round(row["wall_seconds"], 2),
                          row["match"], flush=True)

        for dt in MODELS:
            baseline = out / ("new" if args.eight else "old") / f"{dt}-{tips}-1-site" / "branch-scores.bin"
            for row in data["rows"]:
                if row["tips"] != tips or row["model"] != MODELS[dt][0]:
                    continue
                arm = row["arm"]
                other = out / row["program"] / f"{dt}-{tips}-{row['repetition']}-{arm}" / "branch-scores.bin"
                if not row["match"] or not filecmp.cmp(baseline, other, shallow=False):
                    raise SystemExit(f"Failed equivalence check for {other}")


if __name__ == "__main__":
    main()
