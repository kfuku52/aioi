"""Compare a single-family parallel pruning prototype against the production CLI."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from run import MODELS, digest, generate, measured


# Keep the input, seed, objective, and amount of work fixed across workers.
# The target caps include 96 DNA or 32 protein evaluations after the first
# branch sweeps, based on the previously published 10,000-tip traces.
FIXED = {128: {"dna": 400, "aa": 400},
         1000: {"dna": 51000, "aa": 46000},
         10000: {"dna": 544616, "aa": 504122}}
SPECIES = {128: 32, 1000: 250, 10000: 1000}
PHASES = ["branch_optimization", "branch_coordinate_verify", "sequence_parameter_fit", "native_prepare",
          "reconciliation_evaluate", "final_verification", "parameter_diagnostics"]


def fingerprint(value):
    blob = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def design(tier):
    if tier == "small":
        return [(128, 0, None, ["stock", 8])]
    if tier == "medium":
        # One production control followed by three counterbalanced repetitions.
        return [(1000, 0, None, ["stock"]), (1000, 1, None, [1, 2, 4, 8]),
                (1000, 2, None, [8, 4, 2, 1]), (1000, 3, None, [4, 1, 8, 2])]
    if tier == "target":
        return [(10000, 0, None, ["stock", 4])]
    if tier == "cpu":
        return [(1000, 1, 20, [1, 4]), (1000, 2, 20, [4, 1])]
    raise ValueError(tier)


def valid_fit(row, fit):
    if row["exit"]!=6 or row["timed_out"] or not fit["scores"]["feasible"]:
        return False
    if fit["runtime"]["threads"] != row["threads"] or row["verified"] != 1:
        return False
    if not abs(row["final_rec_difference"]) <= 1e-7:
        return False
    if row["cap_cpu"]:
        return row["reason"]=="max-cpu-seconds"
    # A branch trial reserves an additional evaluation for its verification.
    return row["reason"]=="max-evaluations" and 0<row["evaluations"]<=row["cap_evaluations"]


def model_trials(root, inputs, stock, probe, shapes=((10000, "balanced"), (1000, "balanced"), (1000, "two-ladders"))):
    rows = []
    references = {}
    # Two 500-tip ladders have just two internal nodes at most heights.
    # Depth stays below the parser's 512-level ceiling.
    def ladder(first):
        tree = f"g{first:05d}:0.08"
        for index in range(first+1, first+500):
            tree = f"({tree},g{index:05d}:0.08):0.08"
        return tree

    spine = root/"two-ladders.nwk"
    spine.write_text(f"({ladder(0)},{ladder(500)});\n")
    for n, shape in shapes:
        balanced = shape=="balanced"
        for rep, arms in enumerate([["stock"], [1, 2, 4, 8], [8, 4, 2, 1], [4, 1, 8, 2]]):
            for dt in MODELS:
                files = inputs[n, dt]
                tree = files["gene-tree"] if balanced else spine
                for arm in (arms if dt=="dna" else reversed(arms)):
                    exe, threads = (stock, 1) if arm=="stock" else (probe, arm)
                    cmd = [str(exe), str(files["alignment"]), str(tree), dt, str(threads)]
                    row = dict(model=MODELS[dt][0], tips=n, shape=shape, tree_sha256=digest(tree),
                               alignment_sha256=digest(files["alignment"]), repetition=rep, arm=arm, threads=threads,
                               command=cmd, start_utc=datetime.now(timezone.utc).isoformat(), load_before=os.getloadavg())
                    try:
                        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                        row.update(exit=proc.returncode, error=proc.stderr)
                        if proc.returncode in (0, 4) and proc.stdout:
                            row.update(json.loads(proc.stdout))
                    except subprocess.TimeoutExpired:
                        row["exit"] = 124
                    row["load_after"] = os.getloadavg()
                    if arm=="stock":
                        references[n, shape, dt] = row.get("scores")
                    row["matches_stock"] = row.get("scores") is not None and row.get("scores")==references.get((n, shape, dt))
                    row["valid"] = row["exit"]==0 and row.get("verified") is True and row["matches_stock"]
                    rows.append(row)
                    print("model-trials", shape, dt, rep, arm, row["exit"], row.get("wall_seconds"), flush=True)
                    (root/"kernel-results.json").write_text(json.dumps(rows, indent=2)+"\n")
    return all(r["valid"] for r in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True, type=Path)
    parser.add_argument("--prototype", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--kernels", type=Path, nargs=2, metavar=("STOCK", "PROBE"),
                        help="Also benchmark six model updates on balanced and ladder-shaped trees")
    parser.add_argument("--tiers", nargs="*", choices=["small", "medium", "target", "cpu"],
                        default=["small", "medium", "target", "cpu"])
    args = parser.parse_args()
    root = args.directory.resolve()
    inputs = {}
    hashes = {}
    sizes = {case[0] for tier in args.tiers for case in design(tier)}
    if args.kernels:
        sizes.update((1000, 10000))
    if not sizes:
        parser.error("Select a tier or supply the two kernel executables")
    root.mkdir(parents=True, exist_ok=False)
    for n in sorted(sizes):
        for dt in MODELS:
            inputs[n, dt] = generate(root/"inputs"/f"{dt}-{n}", SPECIES[n], n, dt)
            hashes[n, dt] = {k: digest(v) for k, v in inputs[n, dt].items()}
    bins = {k: p.resolve() for k, p in (("stock", args.stock), ("probe", args.prototype))}
    meta = dict(host=platform.platform(), cpu_count=os.cpu_count(),
                binary_sha256={k: digest(p) for k, p in bins.items()}, tiers=args.tiers)
    (root/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")

    references = {}
    ok = True
    for tier in args.tiers:
        for n, rep, cpu, arms in design(tier):
            for dt in MODELS:
                # Reverse the order for protein. Equivalence is checked after
                # all scheduled arms, including those preceding their control.
                for arm in (arms if dt=="dna" else reversed(arms)):
                    stock = arm=="stock"
                    threads = 1 if stock else arm
                    path = root/f"{tier}-{dt}-{n}-{rep}-{arm}"
                    path.mkdir()
                    model = MODELS[dt][0]
                    cap = 1000000000 if cpu else FIXED[n][dt]
                    cmd = [str(bins["stock" if stock else "probe"]), "infer"]
                    for name, inp in inputs[n, dt].items():
                        cmd.extend(["--"+name, str(inp)])
                    cmd.extend(["--datatype", dt, "--model", model, "--reconciliation", "DTL",
                                "--root-search", "all", "--root-support", "off", "--threads", str(threads),
                                "--max-evaluations", str(cap), "--max-rounds", "10000",
                                "--profile-timing", str(path/"timing.json"), "--prefix", str(path/"fit")])
                    if cpu:
                        cmd.extend(["--max-cpu-seconds", str(cpu)])
                    row = dict(tier=tier, tips=n, model=model, arm=arm, threads=threads, repetition=rep,
                               input_sha256=hashes[n, dt], cap_evaluations=cap, cap_cpu=cpu, wall_limit=600,
                               start_utc=datetime.now(timezone.utc).isoformat(), load_before=os.getloadavg(),
                               command=cmd)
                    row.update(measured(cmd, path, row["wall_limit"]))
                    row["load_after"] = os.getloadavg()
                    valid = row["exit"] in (0, 6) and (path/"fit.run.json").is_file()
                    if valid:
                        f = json.loads((path/"fit.run.json").read_text())
                        timing = json.loads((path/"timing.json").read_text())
                        row.update(status=f["status"], reason=f["search"]["stop_reason"], scores=f["scores"],
                                   evaluations=f["search"]["evaluations"], cpu_receipt=f.get("cpu_budget"),
                                   verified=f["search"]["final_verification_evaluations"],
                                   final_rec_difference=f["final_reconciliation_log_difference"],
                                   parallel_levels=timing.get("parallel_levels", 0), parallel_rows=timing.get("parallel_rows", 0),
                                   phases={k: timing["phases"][k]["inclusive_seconds"] for k in PHASES})
                        row["output_hashes"] = {k: fingerprint(f[k]) for k in
                                                ("scores", "model", "substitution_Q", "search", "search_budget", "reconciliation_state")}
                        for name in ["gene_tree.nwk", "search.jsonl"]:
                            row["output_hashes"][name] = digest(path/("fit."+name))
                        if stock:
                            references[n, model] = row["output_hashes"]
                        valid = valid_fit(row, f)
                    row["valid"] = valid
                    ok = ok and valid
                    (path/"measurement.json").write_text(json.dumps(row, indent=2)+"\n")
                    print(path.name, row["exit"], round(row["wall_seconds"], 2), round(row["process_cpu_seconds"], 2),
                          row.get("scores", {}).get("objective_value"), flush=True)
    result = []
    for path in sorted(root.glob("*/measurement.json")):
        row = json.loads(path.read_text())
        if not row["cap_cpu"]:
            row["matches_stock"] = row.get("output_hashes")==references.get((row["tips"], row["model"])) and row["valid"]
            ok = ok and row["matches_stock"]
        result.append(row)
    (root/"results.json").write_text(json.dumps({"environment": meta, "rows": result}, indent=2)+"\n")
    if args.kernels:
        kernels = [p.resolve() for p in args.kernels]
        ok = model_trials(root, inputs, *kernels) and ok
        (root/"kernel-complete.json").write_text(json.dumps(dict(ok=ok, sha256=[digest(p) for p in kernels]))+"\n")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
