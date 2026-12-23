"""Paired 502-tip recurrent length trials and separate X/C regression replay.

Run measure then verify on the same private scratch directory. Use a second
new directory for factorial. The archived .cmd is only checked by SHA-256.
"""
import argparse
import csv
import inspect
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

import xc_speed as speed
from xc_speed import check, digest, dump, now, sha

HERE = Path(__file__).resolve().parent
PLAN = HERE / "xc_branch_502_20261223.json"
P = json.loads(PLAN.read_bytes())
CASE = P["case"]
ARMS = ("old", "new")
IDENTITIES = ("record_sha256", "tree_sha256", "trace_sha256", "quality_sha256", "map_sha256")


def preflight(opts):
    check(__debug__, "Enable Python assertions")
    for name, checksum in P["dependencies"].items():
        check(sha(HERE / name) == checksum, f"Changed dependency {name}")
    binaries = dict(old=opts.baseline.resolve(strict=True), new=opts.candidate.resolve(strict=True))
    hashes = {arm: sha(path) for arm, path in binaries.items()}
    check(hashes["old"] == P["baseline_sha256"], "Unexpected baseline")
    check(hashes["new"] == (opts.candidate_sha256 or P["candidate_sha256"]), "Unexpected candidate")
    check(hashes["old"] != hashes["new"], "Identical executables")
    return binaries, hashes


def workload(opts):
    roots = dict(repeat=opts.repeat_root.resolve(), scope=opts.scope_root.resolve())
    args, start = speed.prepare(P, CASE, roots)
    check(len(start[0]) == 502, "Wrong start")
    return [*args, "--prefix", "fit"], start


def schedule():
    check(len(P["order"]) == P["timed_pairs"] + P["warmup_pairs"] == 4, "Pair count")
    for pair, order in enumerate(P["order"]):
        check(order == ("old-new" if pair % 2 else "new-old"), "Pair order")
        for arm in order.split("-"):
            yield pair, arm, f"{pair}-{arm}"


def measure(opts):
    binaries, hashes = preflight(opts)
    args, _ = workload(opts)
    d = opts.directory
    d.mkdir(mode=0o700)
    protocol = dict(started=now(), platform=platform.platform(), python=platform.python_version(),
                    binaries=hashes, plan=sha(PLAN), thread_env=speed.THREAD_ENV,
                    collector=digest([inspect.getsource(f) for f in (preflight, workload, schedule, measure)]))
    dump(d / "protocol.json", protocol)
    errors = []
    for pair, arm, name in schedule():
        folder = d / name
        folder.mkdir()
        row = dict(pair=pair, arm=arm, warmup=pair < P["warmup_pairs"], started=now())
        try:
            command = [str(binaries[arm]), *args]
            row.update(speed.measure(folder, command, P["watchdog_seconds"]))
        except OSError as error:
            row.update(status="failed", error=str(error))
        row["ended"] = now()
        dump(folder / "measurement.json", row)
        print(name, row["status"], row.get("wall_s"), row.get("error", ""), flush=True)
        if row["status"] != "partial" or row["exit_code"] != P["expected"]["exit_code"]:
            errors.append(name)
    check(preflight(opts)[1] == hashes and sha(PLAN) == protocol["plan"], "Protocol changed")
    check(workload(opts)[0] == args, "Inputs changed")
    dump(d / "finished.json", dict(finished=now()))
    check(not errors, f"Unexpected process outcomes {errors}")


def factorial(opts):
    binaries, hashes = preflight(opts)
    d = opts.directory.resolve()
    d.mkdir(mode=0o700)
    n = P["factorial_backgrounds"]
    plan = HERE / "xc_factorial_20261223.json"
    raw = plan.read_bytes()
    check(json.loads(raw)["binary_sha256"] == hashes["old"] and raw.count(hashes["old"].encode()) == 1,
          "Unexpected factorial baseline")
    # Put byte-identical scripts beside an isolated candidate plan. Imports
    # of the remaining study helpers still resolve from the supplied copy.
    copy = d / "candidate-study"
    copy.mkdir()
    for name in ("xc_factorial.py", "xc_factorial_summary.py"):
        (copy / name).write_bytes((HERE / name).read_bytes())
        check(sha(copy / name) == P["dependencies"][name], "Study code changed")
    patched = raw.replace(hashes["old"].encode(), hashes["new"].encode())
    (copy / plan.name).write_bytes(patched)
    check(json.loads(patched) == dict(json.loads(raw), binary_sha256=hashes["new"]), "Study plan changed")
    env = dict(os.environ, **speed.THREAD_ENV, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(d),
               PYTHONPATH=str(HERE) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    summaries = {}
    for arm, source in zip(ARMS, (HERE, copy)):
        dest = d / arm
        subprocess.run([sys.executable, "-B", source / "xc_factorial.py", "--aioi", binaries[arm],
                        "--directory", dest, "--replicates", str(n)], check=True, env=env, cwd=d)
        manifest = json.loads((dest / "manifest.json").read_bytes())
        check(manifest["exe"] == hashes[arm] and manifest["replicates"] == n and
              (dest / plan.name).read_bytes() == (raw if arm == "old" else patched), "Study identity")
        with (d / f"{arm}.log").open("w") as log:
            subprocess.run([sys.executable, "-B", source / "xc_factorial_summary.py", dest, d / f"{arm}.csv"],
                           env=env, cwd=d, check=True, stdout=log)
        rows = []
        for line in (dest / "runs.jsonl").read_text().splitlines():
            row = json.loads(line)
            for key in ("rss", "seconds", "infer_seconds", "evaluate_seconds"):
                del row[key]
            rows.append(row)
        check(len(rows) == n * 16, "Incomplete study")
        summaries[arm] = dict(truth=sha(dest / "truth.jsonl"), results=digest(rows),
                              count=len(rows), fields=len(rows[0]))
    check(preflight(opts)[1] == hashes, "Study inputs changed")
    dump(d / "comparison.json", dict(binaries=hashes, plans=[sha(plan), sha(copy / plan.name)],
                                     backgrounds=n, results=summaries))
    check(summaries["old"] == summaries["new"], "Factorial difference")
    print("Matched factorial", summaries["old"])


def read(path):
    return json.loads(path.read_bytes())


def progress(folder, wall, cap):
    """Bound the interrupted fit with the last rescore and search-end checkpoints."""
    records = [json.loads(s) for s in (folder / "progress.jsonl").read_text().splitlines()]
    check(records[-1]["event"] == "complete" and records[-1]["exit_code"] == 6, "Progress incomplete")

    peaks = {}

    def when(action, count, phase=None, completed=None):
        # The periodic writer may repeat a stale snapshot throughout fitting.
        for r in records:
            if (r["action"] == action and r["evaluations"] == count and
                    (phase is None or r["phase"] == phase)):
                if completed is not None:
                    work = r["phase_work"]
                    check(work and work["unit"] == "candidate" and work["total"] == 1
                          and work["completed"] == completed, "Rescore checkpoint mismatch")
                if action == "search_end" or phase == "root_support":
                    key = "search_peak_mib" if action == "search_end" else "verified_peak_mib"
                    peaks[key] = r["peak_rss_bytes"] / 2**20
                return r["elapsed_seconds"] - r["snapshot_age_seconds"]
        raise ValueError(f"Missing checkpoint {action} {count} {phase}")

    scan = when("round_start", 1)
    rescore = when("checkpoint", 1001, "conversion_tract_rescore", 0)
    fit = when("checkpoint", 1002, "conversion_tract_rescore", 1)
    stop = when("search_end", cap)
    verified = when("phase_start", cap, "root_support")
    report = when("phase_start", cap, "recurrent_conversion_profile")
    reported = when("phase_start", cap, "parameter_diagnostics")
    check(0 < scan < rescore < fit < stop < verified < report < reported < wall, "Phase order")
    times = dict(initial=scan, nni=rescore-scan, rescore=fit-rescore, fit=stop-fit,
                 verification=verified-stop, diagnostics=report-verified,
                 profile=reported-report, residual=wall-reported)
    return times, peaks


def examine(folder, command, row, start):
    check(row["status"] == "partial" and 0 < row["wall_s"] < P["watchdog_seconds"]
          and row["cpu_s"] > 0 and row["peak_rss_bytes"] > 0, "Process outcome")
    run = folder / "fit.run.json"
    j = read(run)
    check(read(folder / "command.json") == j["arguments"] == command, "Unexpected command")
    check(run.read_bytes() == (folder / "fit.diagnostics.json").read_bytes() ==
          (folder / "stdout").read_bytes(), "Diagnostics differ")
    for flag, (_, _, checksum) in (P["shared_inputs"] | CASE["inputs"]).items():
        check(j["inputs"][flag.replace("-", "_")]["sha256"] == checksum, flag)
    result = speed.inspect(folder, CASE, row, start, P["threads"])
    for key, value in P["expected"].items():
        check(row[key] == value, f"Unexpected {key}")
    s, v, m = j["search"], j["conversion_search"], j["model"]
    cap = int(CASE["options"]["max-evaluations"])
    stage, = j["search_budget"]["stages"]
    work = 1 + row["candidates"] + row["rescored"] + row["branch_trials"]
    check(j["status"] == "budget_exhausted" and stage["stage"] == "conversion_search"
          and stage["completed_neighborhoods"] == 1 and stage["completed_rounds"] == 0
          and stage["stop_reason"] == row["stop"] and s["rounds"] == 1
          and stage["evaluations"] == s["evaluations"] == cap == work, "Work mismatch")
    check(m["substitution"] == "GTR+R4" and m["datatype"] == "dna" and m["eta"] == 0
          and m["parameter_mode"] == "fixed" and m["reconciliation"] == "DTLX"
          and m["dtl_mode"] == "undated" and j["runtime"]["species"] == 24, "Model mismatch")
    check(s["root_search_mode"] == "fixed" and s["topology_moves"] == "nni"
          and s["candidate_refinements"] == v["workers"] == 1
          and s["parameter_schedule"] == "fixed_conversion_branch_sweeps"
          and not any(v[k] for k in ("rate_trials", "guide_trials", "local_nni_trials")), "Search mismatch")
    p = j["recurrent_conversion_profile"]
    check(p["ancestry"] == v["ancestry"] == "lca" and min(row["pairs"]) > 0
          and v["status"] == "ok" and p["mean_length"] == 100 and p["distance"] == .01, "Eligibility")
    scores = row["scores"]
    check(scores["feasible"] and scores["objective_kind"] == "joint_tree_ml"
          and abs(scores["objective_value"] - (scores["log_sequence"] + scores["log_reconciliation"])) < 1e-7
          and abs(row["joint_c"] - v["selection_joint"]) < 1e-7, "Objective mismatch")
    trace = [json.loads(l) for l in (folder / "fit.search.jsonl").read_text().splitlines()]
    check(trace[0]["action"] == "conversion-start" and trace[0]["evaluation"] == 1
          and trace[0]["selection_objective"] == v["initial_joint"]
          and trace[-1]["action"] == "conversion-stop" and trace[-1]["evaluation"] == cap
          and trace[-1]["selection_objective"] == v["selection_joint"]
          and sum(t["action"] == "conversion-nni" for t in trace) == s["accepted_moves"], "Trace mismatch")
    row["phases"], row["peaks"] = progress(folder, row["wall_s"], cap)
    row.update(moves=s["accepted_moves"], initial_score=v["initial_joint"], score=v["selection_joint"],
               quality_sha256=sha(folder / "fit.species_quality.used.tsv"))
    return result


def paired(pair, old, new, trees):
    rf = speed.rf(trees["old"], trees["new"])
    check(not any(rf.values()), f"RF mismatch in pair {pair}")
    result = dict(pair=pair, order=P["order"][pair], old_wall=old["wall_s"], new_wall=new["wall_s"],
                  speedup=old["wall_s"]/new["wall_s"], branch_trials=old["branch_trials"],
                  rf=rf["unrooted"], rooted_rf=rf["rooted"], delta_score=new["score"]-old["score"],
                  evaluations=old["evaluations"], candidates=old["candidates"], rescored=old["rescored"],
                  moves=old["moves"], branch_updates=old["updates"], stop=old["stop"],
                  log_sequence=old["scores"]["log_sequence"], log_reconciliation=old["scores"]["log_reconciliation"],
                  ordinary=old["scores"]["objective_value"], log_c=old["log_c"],
                  old_score=old["score"], new_score=new["score"], fit_ratio=old["phases"]["fit"]/new["phases"]["fit"])
    for row in (old, new):
        values = dict(start_utc=row["started"], exit=row["exit_code"], cpu=row["cpu_s"],
                      rss_mib=row["peak_rss_bytes"]/2**20, load1=row["load"][0], **row["phases"], **row["peaks"])
        result.update({row["arm"] + "_" + key: v for key, v in values.items()})
    result.update({k: old[k] for k in IDENTITIES})
    return result


def verify(opts):
    binaries, hashes = preflight(opts)
    args, start = workload(opts)
    d = opts.directory
    protocol = read(d / "protocol.json")
    check(protocol["plan"] == sha(PLAN) and hashes == protocol["binaries"]
          and protocol["thread_env"] == speed.THREAD_ENV and protocol["collector"] ==
          digest([inspect.getsource(f) for f in (preflight, workload, schedule, measure)]), "Protocol mismatch")
    finished = read(d / "finished.json")["finished"]
    rows, pairs, trees = [], [], {}
    previous = protocol["started"]
    for pair, arm, name in schedule():
        folder = d / name
        row = read(folder / "measurement.json")
        check(pair == row["pair"] and row["arm"] == arm and row["warmup"] == (pair == 0)
              and previous <= row["started"] <= row["ended"] <= finished, f"Order mismatch {name}")
        previous = row["ended"]
        trees[arm] = examine(folder, [str(binaries[arm]), *args], row, start)
        if rows:
            for key in IDENTITIES:
                check(row[key] == rows[0][key], f"Changed {key} in {name}")
        rows.append(row)
        if len(trees) == 2:
            a, b = sorted(rows[-2:], key=lambda r: ARMS.index(r["arm"]))
            pairs.append(paired(pair, a, b, trees))
            trees.clear()
    timed = pairs[P["warmup_pairs"]:]
    result = dict(rows=rows, pairs=pairs, median_ratio=median(p["speedup"] for p in timed),
                  fit_median_ratio=median(p["fit_ratio"] for p in timed))
    for arm in ARMS:
        result[arm] = {k: median(p[f"{arm}_{k}"] for p in timed) for k in ("wall", "cpu", "fit", "rss_mib")}
        result[arm]["peak_mib"] = max(p[f"{arm}_rss_mib"] for p in timed)
    with (d / "pairs.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=timed[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(timed)
    dump(d / "summary.json", result)
    print("Verified", len(rows), "intentional partial stops, median paired wall ratio", result["median_ratio"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("measure", "verify", "factorial"))
    parser.add_argument("--directory", required=True, type=Path, help="private scratch output directory")
    parser.add_argument("--baseline", required=True, type=Path, help="pinned installed da99e8cb executable")
    parser.add_argument("--candidate", required=True, type=Path, help="installed 02fd8728 executable")
    parser.add_argument("--candidate-sha256", help="explicit digest for an independently rebuilt candidate")
    parser.add_argument("--repeat-root", type=Path, help="archive containing real2 (measure and verify)")
    parser.add_argument("--scope-root", type=Path, help="archive containing panel and final (measure and verify)")
    opts = parser.parse_args()
    if opts.action == "factorial":
        factorial(opts)
    elif not (opts.repeat_root and opts.scope_root):
        parser.error("measure and verify require --repeat-root and --scope-root")
    elif opts.action == "measure":
        measure(opts)
    else:
        verify(opts)


if __name__ == "__main__":
    main()
