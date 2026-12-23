"""Paired, serial, end-to-end recurrent DNA checks on the frozen OG0000042 inputs."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

from trees import parse, summary

SUITE = Path(__file__).with_name("xc_speed_20261223.json")
ARMS = ("baseline", "candidate")
THREAD_ENV = dict(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare(config, case, roots):
    # The archived command arrays are provenance only. Never execute them
    # or use their binary paths, output destinations or option strings.
    archive, expected = case["command_source"]
    check(sha(roots["repeat"] / archive) == expected, archive)
    files = {}
    for flag, (source, relative, checksum) in (config["shared_inputs"] | case["inputs"]).items():
        path = roots[source] / relative
        check(sha(path) == checksum, f"Changed input {relative}")
        files[flag] = str(path)
    args = [case["action"], "--threads", str(config["threads"])]
    for flag, value in (files | config["common"] | case["options"]).items():
        args.extend(["--" + flag, value])
    return args, summary(parse(Path(files["gene-tree"]).read_text()))


def measure(folder, command, limit):
    dump(folder / "command.json", command)
    env = dict(os.environ, **THREAD_ENV)
    with (folder / "stdout").open("wb") as out, (folder / "stderr").open("wb") as err:
        load = os.getloadavg()
        start = time.perf_counter()
        child = subprocess.Popen(command, cwd=folder, stdout=out, stderr=err, env=env)
        # wait4 measures this child alone, including final output and shutdown.
        while True:
            pid, status, usage = os.wait4(child.pid, os.WNOHANG)
            if pid:
                break
            if time.perf_counter() - start >= limit:
                os.kill(child.pid, 9)
                _, status, usage = os.wait4(child.pid, 0)
                break
            time.sleep(.002)
        wall = time.perf_counter() - start
        child.returncode = code = os.waitstatus_to_exitcode(status)
    state = {0: "success", 6: "partial"}.get(code, "failed")
    return dict(status="timeout" if wall >= limit else state, exit_code=code, load=load,
                wall_s=wall, cpu_s=usage.ru_utime + usage.ru_stime,
                peak_rss_bytes=usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024))


def rf(a, b):
    check(a[0] == b[0], "Different leaf sets")
    return dict(rooted=len(a[1] ^ b[1]), unrooted=len(a[2] ^ b[2]))


def inspect(folder, case, row, start, threads):
    record = json.loads((folder / "fit.run.json").read_text())
    check(record["exit_code"] == row["exit_code"], "Exit mismatch")
    runtime = record["runtime"]
    check([runtime[k] for k in ("sequences", "sites", "patterns")] == case["dimensions"], "Dimensions")
    check(runtime["threads"] == runtime["threads_requested"] == threads, "Worker count")
    search, scores = record["search"], record["scores"]
    conversion = record.get("conversion_search", {})
    profile = record["recurrent_conversion_profile"]
    check(profile["status"] == "ok", "Missing recurrent score")
    if case["action"] == "infer":
        budget = record["search_budget"]
        check(search["evaluations"] <= budget["evaluation_ceiling"] == int(case["options"]["max-evaluations"]),
              "Evaluation budget")
        check(search["rounds"] <= budget["round_ceiling_per_start"] == int(case["options"]["max-rounds"]),
              "Round budget")
        check(conversion["mode"] == "recurrent" and conversion["branch_trials"] > 0, "No recurrent sweep")
        check(conversion["log_mixture_ratio"] == profile["log_likelihood_ratio"], "Recurrent replay")
    else:
        check(search["evaluations"] == 1 and not search["branch_updates"], "Tree was refitted")
    tree = folder / "fit.gene_tree.nwk"
    result = summary(parse(tree.read_text()))
    hits = profile["map_tracts"]
    row.update(rf_start=rf(start, result), tree_sha256=sha(tree),
               trace_sha256=sha(folder / "fit.search.jsonl"), scores=scores,
               log_c=profile["log_likelihood_ratio"],
               joint_c=scores["objective_value"] + profile["log_likelihood_ratio"],
               mean_x=record["x1_root_mixture"]["mean_X"], mean_tracts=profile["mean_tracts"],
               pairs=[profile["terminal_pairs"], profile["ancestral_pairs"]],
               map_intervals=[[h["scope"], h["start"], h["end"]] for h in hits],
               map_sha256=digest(hits), stop=search["stop_reason"], evaluations=search["evaluations"],
               rounds=search["rounds"], candidates=search["topology_candidates"],
               updates=search["branch_updates"], branch_trials=conversion.get("branch_trials", 0),
               rescored=conversion.get("rescored_neighbors", 0))
    # Compare all fields except argv (paths) and variable timing and memory.
    del record["arguments"], runtime["seconds"], runtime["peak_rss_bytes"]
    row["record_sha256"] = digest(record)
    return result


def run_case(config, case, prepared, binaries, directory):
    args, start = prepared
    rows, pairs = [], []
    for rep in range(-config["warmup_pairs"], config["timed_pairs"]):
        results, topologies = {}, {}
        for arm in (ARMS if rep % 2 == 0 else ARMS[::-1]):
            folder = directory / f"{case['name']}-{rep}-{arm}"
            folder.mkdir()
            row = dict(arm=arm, pair=rep, warmup=rep < 0, started=now())
            try:
                command = [str(binaries[arm]), *args, "--prefix", "fit"]
                row.update(measure(folder, command, config["watchdog_seconds"]))
                if row["status"] in ("success", "partial"):
                    topologies[arm] = inspect(folder, case, row, start, config["threads"])
            except (OSError, ValueError, KeyError, AssertionError, IndexError) as exc:
                row["error"] = str(exc)
                if row.get("status") != "partial":
                    row["status"] = "failed"
            rows.append(row)
            results[arm] = row
            dump(folder / "measurement.json", row)
            print(case["name"], rep, arm, row["status"], row.get("wall_s"), row.get("error", ""), flush=True)
        pair = dict(pair=rep, warmup=rep < 0, equivalent=False)
        if len(topologies) == 2:
            first, second = (results[k] for k in ARMS)
            pair["rf"] = rf(*(topologies[k] for k in ARMS))
            pair["changed"] = [k for k in ("tree_sha256", "trace_sha256", "record_sha256", "map_sha256")
                               if first[k] != second[k]]
            pair["equivalent"] = not pair["changed"] and not any(pair["rf"].values())
            if all(r["status"] == "success" for r in results.values()):
                pair["wall_ratio"] = first["wall_s"] / second["wall_s"]
        pairs.append(pair)
    timed = [r for r in rows if not r["warmup"]]
    stable = len({r.get("record_sha256") for r in rows}) == 1
    valid = stable and all(p["equivalent"] and "wall_ratio" in p for p in pairs)
    report = dict(rows=rows, pairs=pairs, valid=valid, timed_status=Counter(r["status"] for r in timed),
                  warmup_status=Counter(r["status"] for r in rows if r["warmup"]))
    if valid:
        report["median_paired_speedup"] = median(p["wall_ratio"] for p in pairs if not p["warmup"])
        for arm in ARMS:
            selected = [r for r in timed if r["arm"] == arm]
            report[arm] = dict(median_wall_s=median(r["wall_s"] for r in selected),
                               median_cpu_s=median(r["cpu_s"] for r in selected),
                               max_rss_mib=max(r["peak_rss_bytes"] for r in selected) / 2**20)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("baseline", "candidate", "repeat-root", "scope-root", "directory"):
        parser.add_argument("--" + flag, required=True, type=Path)
    opts = parser.parse_args()
    config = json.loads(SUITE.read_text())
    roots = dict(repeat=opts.repeat_root.resolve(), scope=opts.scope_root.resolve())
    binaries = {k: getattr(opts, k).resolve() for k in ARMS}
    hashes = {k: sha(v) for k, v in binaries.items()}
    check(hashes["baseline"] == config["baseline_sha256"], "Unexpected baseline")
    cases = [(case, prepare(config, case, roots)) for case in config["cases"]]
    directory = opts.directory.resolve()
    directory.mkdir(mode=0o700, parents=True)
    report = dict(started=now(), platform=platform.platform(), python=platform.python_version(),
                  thread_env=THREAD_ENV, binaries=hashes, suite_sha256=sha(SUITE),
                  driver_sha256=sha(Path(__file__)), cases={})
    dump(directory / "protocol.json", report)
    for case, prepared in cases:
        result = run_case(config, case, prepared, binaries, directory)
        report["cases"][case["name"]] = result
        dump(directory / "summary.json", report)
    report["finished"] = now()
    check(hashes == {k: sha(v) for k, v in binaries.items()}, "Executable changed")
    for case, _ in cases:
        prepare(config, case, roots)
    dump(directory / "summary.json", report)
    return 0 if all(c["valid"] for c in report["cases"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
