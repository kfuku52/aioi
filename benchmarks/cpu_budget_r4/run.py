"""Run the registered synthetic, single-family R4 CPU-budget benchmark (POSIX)."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import time

TIERS = {"quick": [(8, 32, 15), (32, 128, 15)],
         "medium": [(64, 256, 120), (250, 1000, 120)],
         "target": [(1000, 10000, 300)]}
MODELS = {"dna": ("GTR+R4", "ACGT", 768), "aa": ("LG+R4", "ACDEFGHIKLMNPQRSTVWY", 256)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(directory, species, leaves, datatype):
    directory.mkdir(parents=True, exist_ok=True)
    model, alphabet, length = MODELS[datatype]
    rng = random.Random(422)
    seqs = {}
    labels = [f"g{i:05d}" for i in range(leaves)]
    taxa = [f"s{i:04d}" for i in range(species)]

    def grow(names, seq=None):
        if len(names) == 1:
            if seq is not None:
                seqs[names[0]] = seq
            return names[0] + ":0.08"
        children = []
        for group in (names[:len(names)//2], names[len(names)//2:]):
            child = None if seq is None else ''.join(
                rng.choice(alphabet.replace(base, '')) if rng.random() < .08 else base for base in seq)
            children.append(grow(group, child))
        return '(' + ','.join(children) + '):0.08'

    grow(labels, ''.join(rng.choices(alphabet, k=length)))
    initial = labels.copy()
    initial[1], initial[leaves//4] = initial[leaves//4], initial[1]
    files = {"species-tree": ("species.nwk", grow(taxa).removesuffix(":0.08")+";\n"),
             "gene-tree": ("gene.nwk", grow(initial).removesuffix(":0.08")+";\n"),
             "mapping": ("mapping.tsv", "gene\tspecies\n"+''.join(
                 f"{g}\t{taxa[i*species//leaves]}\n" for i, g in enumerate(labels))),
             "alignment": ("alignment.fa", ''.join(f">{g}\n{seqs[g]}\n" for g in labels))}
    inputs = {}
    for key, (name, content) in files.items():
        inputs[key] = directory / name
        inputs[key].write_text(content)
    return inputs


def measured(cmd, directory, wall_limit):
    start = time.monotonic()
    timed_out = False
    with (directory/"stderr").open("w") as err, subprocess.Popen(
            cmd, stderr=err, stdout=subprocess.DEVNULL) as proc:
        while True:
            pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
            if pid:
                break
            if time.monotonic()-start >= wall_limit:
                proc.kill()
                _, status, usage = os.wait4(proc.pid, 0)
                timed_out = True
                break
            time.sleep(.02)
        proc.returncode = os.waitstatus_to_exitcode(status)
    return dict(exit=proc.returncode, timed_out=timed_out, wall_seconds=time.monotonic()-start,
                process_cpu_seconds=usage.ru_utime+usage.ru_stime,
                peak_rss_bytes=usage.ru_maxrss*(1 if platform.system()=="Darwin" else 1024))


def first_snapshot(snapshots):
    first = min(snapshots, key=lambda s: s["snapshot_cpu_seconds"], default=None)
    if first is None:
        return None
    return {k: first.get(k) for k in ("event", "action", "snapshot_cpu_seconds", "elapsed_seconds",
                                      "evaluations", "total_evaluations", "objective", "log_sequence",
                                      "log_reconciliation")}


def elapsed_scores(primary, row):
    points = [{k: s.get(k) for k in ("elapsed_seconds", "event", "action", "objective", "objective_kind",
                                      "log_sequence", "log_reconciliation", "total_evaluations")}
              for s in primary if s.get("elapsed_seconds") is not None]
    scores = row.get("scores") or {}
    if (row["exit"] in (0, 6) and not row["timed_out"] and row.get("tree_sha256")
            and scores.get("feasible") and scores.get("objective_value") is not None
            and math.isfinite(scores["objective_value"])
            and (row.get("search") or {}).get("final_verification_evaluations", 0) > 0):
        points.append(dict(event="process_return", action=None, elapsed_seconds=row["wall_seconds"],
                           objective=scores["objective_value"], objective_kind=scores["objective_kind"],
                           log_sequence=scores.get("log_sequence"), log_reconciliation=scores.get("log_reconciliation"),
                           total_evaluations=row["search"]["evaluations"]))
    return points


def baseline_crossing(primary, baseline):
    scores = baseline.get("scores") or {}
    target = scores.get("objective_value")
    valid = (baseline["exit"] in (0, 6) and not baseline["timed_out"] and baseline.get("tree_sha256")
             and scores.get("feasible") and scores.get("objective_kind")
             and target is not None and math.isfinite(target))
    crossing = None
    if valid:
        crossing = first_snapshot(s for s in primary if s.get("objective_kind") == scores["objective_kind"]
                                  and s["objective"] >= target - 1e-7)
    return dict(binary_sha256=baseline["binary_sha256"], exit=baseline["exit"], status=baseline["status"],
                stop_reason=(baseline.get("search") or {}).get("stop_reason"),
                objective=target if valid else None, objective_kind=scores.get("objective_kind"),
                absolute_tolerance=1e-7, first_recorded_reach=crossing)


def terminal_comparison(candidate, baseline, target):
    delta = reached = cpu_ratio = wall_ratio = None
    scores = candidate.get("scores") or {}
    candidate_score = scores.get("objective_value")
    if (target["objective"] is not None and candidate["exit"] in (0, 6) and not candidate["timed_out"]
            and candidate.get("tree_sha256") and scores.get("feasible") and candidate_score is not None
            and math.isfinite(candidate_score) and scores.get("objective_kind") == target["objective_kind"]
            and all((arm.get("search") or {}).get("final_verification_evaluations", 0) > 0
                    for arm in (candidate, baseline))):
        delta = candidate_score - target["objective"]
        reached = delta >= -target["absolute_tolerance"]
        if reached:
            if candidate["process_cpu_seconds"] > 0:
                cpu_ratio = baseline["process_cpu_seconds"] / candidate["process_cpu_seconds"]
            if candidate["wall_seconds"] > 0:
                wall_ratio = baseline["wall_seconds"] / candidate["wall_seconds"]
    return dict(baseline_cpu_limit=baseline["cpu_limit"], candidate_cpu_limit=candidate["cpu_limit"],
                objective_difference=delta, reached=reached,
                baseline_over_candidate_process_cpu=cpu_ratio, baseline_over_candidate_wall=wall_ratio)


def run(binary, inputs, directory, datatype, leaves, species, seconds, args, baseline=None, threads=1):
    directory.mkdir(parents=True)  # Never mix results from different executions.
    cmd = [str(binary), "infer"]
    for key, path in inputs.items():
        cmd += ["--"+key, str(path)]
    model, _, length = MODELS[datatype]
    reconciliation = "none" if args.sequence_only else "DTL"
    cmd += ["--model", model, "--datatype", datatype, "--reconciliation", reconciliation,
            "--root-search", "fixed" if args.sequence_only else "all",
            "--root-support", "off", "--threads", str(threads), "--prefix", str(directory/"fit"),
            "--profile-timing", str(directory/"timing.json"), "--progress-log", str(directory/"progress.jsonl"),
            "--progress-interval", "1", "--max-evaluations", str(args.fixed_work or 1000000000),
            "--max-rounds", "10000"]
    if args.fixed_work is None:
        cmd += ["--max-cpu-seconds", str(seconds)]
    row = dict(binary_sha256=digest(binary), input_sha256={k:digest(v) for k,v in inputs.items()},
               host=platform.platform(), command=cmd, leaves=leaves, species=species, sites=length,
               threads_requested=threads, threads_used=None,
               model=model, reconciliation=reconciliation, cpu_limit=None if args.fixed_work else seconds, wall_limit=args.wall_limit)
    row.update(measured(cmd, directory, args.wall_limit))
    record = directory/"fit.run.json"
    row["status"] = "wall_timeout" if row["timed_out"] else "missing_result"
    if record.exists():
        fit = json.loads(record.read_text())
        row.update(status=fit["status"], contract=fit["output_contract"], scores=fit.get("scores"),
                   cpu=fit.get("cpu_budget"), search=fit["search"], patterns=fit.get("runtime", {}).get("patterns"),
                   threads_used=fit.get("runtime", {}).get("threads"),
                   reconciliation_verification_difference=fit.get("final_reconciliation_log_difference"))
        tree = directory/"fit.gene_tree.nwk"
        if tree.exists():
            row["tree_sha256"] = digest(tree)
    progress = directory/"progress.jsonl"
    snapshots = [json.loads(line) for line in progress.read_text().splitlines() if line.endswith('}')] if progress.exists() else []
    # Stage-local seed/probe scores can use different model parameters.
    committed = [s for s in snapshots if s["stage"]=="primary_search" and s.get("scope", "search")=="search"
                 and s.get("objective") is not None]
    primary = [s for s in committed if s.get("snapshot_cpu_seconds") is not None]
    wall = elapsed_scores(committed, row)
    verified_return = bool(wall and wall[-1]["event"] == "process_return")
    row["wall_checkpoints"] = {
        point: next((s for s in reversed(wall) if s["elapsed_seconds"] <= point), None)
        if point <= row["wall_seconds"] or verified_return else None
        for point in (15, 30, 60, 90, 120, 180, 300, 600)
    }
    row["first_topology_move"] = first_snapshot(s for s in primary if s.get("event") == "update"
                                               and s.get("action") in ("nni", "nni-batch", "spr", "spr-batch"))
    if baseline is not None:
        target = baseline_crossing(primary, baseline)
        target["first_wall_reach"] = None
        if target["objective"] is not None and (baseline.get("search") or {}).get("final_verification_evaluations", 0) > 0:
            target["first_wall_reach"] = next((s for s in wall if s["objective_kind"] == target["objective_kind"]
                                               and s["objective"] >= target["objective"] - target["absolute_tolerance"]), None)
        row["baseline_target"] = target
        row["terminal_comparison"] = terminal_comparison(row, baseline, target)
    row["first_scored_cpu"] = primary[0]["snapshot_cpu_seconds"] if primary else None
    row["last_phase"] = snapshots[-1]["phase"] if snapshots else None
    row["checkpoints"] = {}
    for point in [15,30,60,120,300]:
        if point > seconds or args.fixed_work:
            continue
        reached = [s for s in primary if s["snapshot_cpu_seconds"] <= point]
        row["checkpoints"][point] = max((s["objective"] for s in reached), default=None)
    (directory/"measurement.json").write_text(json.dumps(row, indent=2)+"\n")
    print(directory.name, model, leaves, row["status"], round(row["wall_seconds"], 2), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, help="Second binary used as the score reference")
    parser.add_argument("--threads", type=int, default=1, help="Requested threads per fit (default 1)")
    parser.add_argument("--baseline-threads", type=int, help="Override requested threads on the reference arm")
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--tier", choices=TIERS, default="quick")
    parser.add_argument("--datatype", choices=MODELS)
    parser.add_argument("--sequence-only", action="store_true", help="Run the fixed-root sequence-only control")
    parser.add_argument("--leaves", type=int, help="Select one registered size from this tier")
    parser.add_argument("--fixed-work", type=int, help="Use this evaluation cap on both arms, without a CPU limit")
    parser.add_argument("--cpu-seconds", type=float, help="Override the tier's search CPU limit for both arms")
    parser.add_argument("--baseline-cpu-seconds", type=float, help="Override the search CPU limit for the baseline alone")
    parser.add_argument("--wall-limit", type=float, default=600, help="Independent per-process wall timeout")
    args = parser.parse_args()
    rows = []
    root = args.directory.resolve()
    cases = [case for case in TIERS[args.tier] if args.leaves is None or case[1] == args.leaves]
    limits = (args.wall_limit, args.cpu_seconds, args.baseline_cpu_seconds)
    if (not cases or any(x is not None and (not math.isfinite(x) or x <= 0) for x in limits)
            or (args.fixed_work is not None and args.fixed_work < 1)):
        parser.error("Choose a registered size and positive budget")
    if args.baseline_cpu_seconds is not None and args.baseline is None:
        parser.error("--baseline-cpu-seconds requires --baseline")
    if args.threads < 1 or (args.baseline_threads is not None and args.baseline_threads < 1):
        parser.error("Thread counts must be positive")
    if args.baseline_threads is not None and args.baseline is None:
        parser.error("--baseline-threads requires --baseline")
    if args.fixed_work is not None and (args.cpu_seconds is not None or args.baseline_cpu_seconds is not None):
        parser.error("--fixed-work cannot be combined with search CPU limits")
    for species, leaves, seconds in cases:
        seconds = args.cpu_seconds or seconds
        for datatype in ([args.datatype] if args.datatype else MODELS):
            case = root/f"{args.tier}-{leaves}-{datatype}"
            inputs = generate(case/"inputs", species, leaves, datatype)
            baseline = None
            if args.baseline:
                baseline = run(args.baseline.resolve(), inputs, case/"baseline", datatype, leaves, species,
                               args.baseline_cpu_seconds or seconds, args, threads=args.baseline_threads or args.threads)
                rows.append(baseline)
            rows.append(run(args.aioi.resolve(), inputs, case/"candidate", datatype, leaves, species, seconds,
                            args, baseline, args.threads))
    if any(r["exit"] not in (0,6) or r["status"]=="missing_result" for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
