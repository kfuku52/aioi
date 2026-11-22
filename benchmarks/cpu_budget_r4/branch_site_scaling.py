"""Reproduce the fixed-work, within-family R4 branch-rescoring comparison."""
import argparse
from datetime import datetime, timezone
import filecmp
import gzip
import json
import os
from pathlib import Path
import platform
from statistics import median

from run import MODELS, digest, generate, measured
from thread_scaling import FIXED, SPECIES, fingerprint

HISTORICAL = (Path(__file__).resolve().parents[2] / "docs" / "validation" /
              "thread-scaling-r4-20261122" / "measurements.json.gz")
EXACT_FIELDS = ("scores", "model", "substitution_Q", "search", "search_budget", "reconciliation_state")
PHASES = ("branch_coordinate_verify", "branch_optimization", "sequence_parameter_fit", "final_verification")


def execute(executable, arm, repetition, tips, dt, files, file_hashes, destination, *, workers=None):
    if workers is None:
        workers = 1 if arm == "serial" else 4
    cap = FIXED[tips][dt]
    path = destination / f"{dt}-{tips}-{repetition}-{arm}"
    path.mkdir()
    args = [str(executable), "infer"]
    for key, file in files.items():
        args.extend(["--" + key, str(file)])
    args.extend(["--datatype", dt, "--model", MODELS[dt][0], "--reconciliation", "DTL",
                 "--root-search", "all", "--root-support", "off", "--threads", str(workers),
                 "--max-evaluations", str(cap), "--max-rounds", "10000",
                 "--profile-timing", str(path / "timing.json"), "--prefix", str(path / "fit")])
    trace = path / "branch-scores.bin"
    command = ["env", "AIOI_STUDY_BRANCH_TRACE=" + str(trace), *args]
    row = dict(arm=arm, workers=workers, tips=tips, model=MODELS[dt][0], repetition=repetition,
               inputs=file_hashes, command=command, ceiling=cap, wall_limit=600,
               start_utc=datetime.now(timezone.utc).isoformat(), load_before=os.getloadavg())
    row.update(measured(command, path, row["wall_limit"]))
    row["load_after"] = os.getloadavg()
    row["verified"] = False
    required = ["fit.run.json", "timing.json", "fit.gene_tree.nwk", "fit.search.jsonl"]
    row["missing"] = [name for name in required if not (path / name).is_file()]
    if row["exit"] == 6 and not row["timed_out"] and not row["missing"]:
        fit = json.loads((path / "fit.run.json").read_text())
        profile = json.loads((path / "timing.json").read_text())
        row.update(scores=fit["scores"], evaluations=fit["search"]["evaluations"],
                   stop_reason=fit["search"]["stop_reason"], profile_threads=profile["threads"],
                   site_dispatches=profile.get("site_path_dispatches", 0),
                   site_rows=profile.get("site_path_rows", 0),
                   branch_calls=profile["phases"]["branch_coordinate_verify"]["calls"],
                   phases={k: profile["phases"][k]["inclusive_seconds"] for k in PHASES})
        row["hashes"] = {k: fingerprint(fit[k]) for k in EXACT_FIELDS}
        for key in ("gene_tree.nwk", "search.jsonl"):
            row["hashes"][key] = digest(path / ("fit." + key))
        if trace.exists():
            row["branch_trace_sha256"] = digest(trace)
            row["branch_trace_bytes"] = trace.stat().st_size
        row["verified"] = (fit["scores"]["feasible"] and fit["search"]["final_verification_evaluations"] == 1
                           and abs(fit["final_reconciliation_log_difference"]) <= 1e-7
                           and row["stop_reason"] == "max-evaluations" and 0 < row["evaluations"] <= cap
                           and fit["runtime"]["threads"] == workers == profile["threads"])
    else:
        row["stderr"] = (path / "stderr").read_text()[-2000:]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True, help="Original tree-level threading prototype")
    parser.add_argument("--prototype", type=Path, required=True, help="Prototype with branch site bands")
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--sizes", type=int, nargs="+", choices=tuple(FIXED), default=[128, 10000, 1000])
    args = parser.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bins = {"previous": args.previous.resolve(), "site": args.prototype.resolve()}
    program_hashes = {k: digest(p) for k, p in bins.items()}
    old = json.loads(gzip.decompress(HISTORICAL.read_bytes()))["main"]
    if program_hashes["previous"] != old["environment"]["binary_sha256"]["probe"]:
        print("Using a rebuilt previous prototype. Input and output hashes will be checked.", flush=True)
    stock = {(r["tips"], r["model"]): r for r in old["rows"] if r["arm"] == "stock"}
    rows = []
    for tips in args.sizes:
        files = {dt: generate(out / "inputs" / f"{dt}-{tips}", SPECIES[tips], tips, dt) for dt in MODELS}
        hashes = {dt: {k: digest(p) for k, p in v.items()} for dt, v in files.items()}
        design = [["serial", "previous", "site"], ["site", "previous"]]
        if tips == 128:
            design = [["serial", "site"]]
        for rep, arms in enumerate(design, 1):
            for dt in MODELS:
                for arm in (arms if dt == "dna" else reversed(arms)):
                    binary = bins["previous" if arm == "previous" else "site"]
                    row = execute(binary, arm, rep, tips, dt, files[dt], hashes[dt], out)
                    control = stock[tips, row["model"]]
                    row["matches_stock"] = (row["verified"] and row["inputs"] == control["input_sha256"]
                                            and row["hashes"] == control["output_hashes"])
                    rows.append(row)
                    print(tips, dt, rep, arm, row["exit"], round(row["wall_seconds"], 2),
                          row.get("site_dispatches"), row["matches_stock"], flush=True)
                    evidence = dict(binaries=program_hashes, host=platform.platform(), cpu_count=os.cpu_count(),
                                    stock_reference_sha256=digest(HISTORICAL), rows=rows)
                    (out / "measurements.json").write_text(json.dumps(evidence, indent=2) + "\n")

    for tips in args.sizes:
        for dt, (model, _, _) in MODELS.items():
            group = [r for r in rows if r["tips"] == tips and r["model"] == model]
            serial = next(r for r in group if r["arm"] == "serial")
            for r in group:
                if not r["matches_stock"]:
                    raise SystemExit(f"Failed production equivalence: {tips} {model} {r['arm']}")
                active = r["arm"] == "site" and tips >= 1000
                if active != (r["site_dispatches"] > 0 and r["site_rows"] > 0):
                    raise SystemExit(f"Unexpected parallel coverage: {tips} {model} {r['arm']}")
                if r["arm"] != "previous":
                    control_trace = out / f"{dt}-{tips}-1-serial" / "branch-scores.bin"
                    trial_trace = out / f"{dt}-{tips}-{r['repetition']}-{r['arm']}" / "branch-scores.bin"
                    if (r.get("branch_trace_sha256") != serial.get("branch_trace_sha256")
                            or not r.get("branch_trace_bytes") or r["branch_trace_bytes"] % 32
                            or r["branch_trace_bytes"] // 32 > r["branch_calls"]
                            or not filecmp.cmp(control_trace, trial_trace, shallow=False)):
                        raise SystemExit(f"Branch trace mismatch: {tips} {model} {r['arm']}")
            print(tips, model, {a: median(r["wall_seconds"] for r in group if r["arm"] == a)
                                for a in sorted({r["arm"] for r in group})}, flush=True)


if __name__ == "__main__":
    main()
