"""Compare normal single-worker Release builds on the fixed-work R4 fits."""
import argparse
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "benchmarks" / "cpu_budget_r4"))
from branch_site_scaling import execute
from run import MODELS, digest, generate
from thread_scaling import SPECIES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--sizes", nargs="+", type=int, choices=(1000, 10000), default=(1000, 10000))
    args = parser.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=False)
    programs = {"old": args.previous.resolve(), "new": args.candidate.resolve()}
    for arm in programs:
        (out / arm).mkdir()
    control = ROOT / "docs/validation/branch-site-rescore-20261122/measurements.json.gz"
    controls = {(r["tips"], r["model"]): r for r in json.loads(gzip.decompress(control.read_bytes()))["rows"]
                if r["arm"] == "serial"}
    result = {"binaries": {k: digest(p) for k, p in programs.items()}, "control_sha256": digest(control), "rows": []}
    for tips, datatype in ((1000, "dna"), (1000, "aa"), (10000, "aa")):
        if tips not in args.sizes:
            continue
        files = generate(out / "inputs" / f"{datatype}-{tips}", SPECIES[tips], tips, datatype)
        inputs = {k: digest(p) for k, p in files.items()}
        orders = [("old", "new"), ("new", "old")] if tips == 1000 and datatype == "aa" else [("new", "old")]
        for repetition, order in enumerate(orders, 1):
            for program in order:
                row = execute(programs[program], "serial", repetition, tips, datatype, files, inputs, out / program)
                row["program"] = program
                ref = controls[tips, MODELS[datatype][0]]
                row["match"] = row["verified"] and inputs == ref["inputs"] and row["hashes"] == ref["hashes"]
                result["rows"].append(row)
                (out / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
                print(tips, program, round(row["wall_seconds"], 2), row["match"], flush=True)
                if not row["match"]:
                    raise SystemExit("Output differs from the serial fit control")


if __name__ == "__main__":
    main()
