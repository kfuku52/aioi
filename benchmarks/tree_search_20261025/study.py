#!/usr/bin/env python3
"""Serial fixed-work timing, standing five-method refresh, and exact-output audit."""
import argparse
from collections import Counter
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = ROOT / "benchmarks/results/tree-search-20261025"
DATA_ROOT = Path("/opt/benchmark/user/repos/aioi")
CMAKE = DATA_ROOT / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"
BASE_BUILD = BASE / "build-baseline"
NEW_BUILD = ROOT / "build-tree-search"
KERNELS = {"baseline": BASE_BUILD / "aioi_candidate_sequence_benchmark", "candidate": NEW_BUILD / "aioi_candidate_sequence_benchmark"}
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as fair


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def command(args, name, env=None, cwd=None):
    start = time.monotonic()
    with (BASE / (name + ".log")).open("x") as log:
        result = subprocess.run([str(v) for v in args], stdout=log, stderr=subprocess.STDOUT, env=env, cwd=cwd)
    row = dict(command=[str(v) for v in args], cwd=str(cwd or ROOT), exit_code=result.returncode, wall_seconds=time.monotonic()-start)
    dump(BASE / (name + ".json"), row)
    print(name, row, flush=True)
    if result.returncode:
        raise RuntimeError("Command failed; see " + str(BASE / (name + ".log")))


def compile_kernels():
    for name, build, source in (("baseline", BASE_BUILD, BASE / "baseline-source"), ("candidate", NEW_BUILD, ROOT)):
        command(["/usr/bin/c++", "-O3", "-DNDEBUG", "-std=c++20", "-arch", "arm64",
                 "-DAIOI_BENCH_VIEW=" + ("1" if name == "candidate" else "0"),
                 "-I" + str(source / "include"), HERE / "candidate_sequence.cpp", build / "libaioi_core.a",
                 build / "lib/libhmsbeagle.1.dylib", "-Wl,-rpath," + str(build / "lib"),
                 "-o", KERNELS[name]], "compile-kernel-" + fair.sha(HERE / "candidate_sequence.cpp")[:8] + "-" + name)


def kernels():
    protocol = fair.read(HERE / "protocol.json")
    output = BASE / "kernel"
    output.mkdir(exist_ok=False)
    rows = []
    dump(output / "protocol.json", dict(protocol=protocol, host=fair.host(),
         source_sha256=fair.sha(HERE / "candidate_sequence.cpp"),
         binaries={name: fair.engine(KERNELS[name]) for name in ("baseline", "candidate")}))
    for index, workload in enumerate(protocol["kernel"]["workloads"]):
        for rep in range(-protocol["kernel"]["warmups"], protocol["kernel"]["paired_repetitions"]):
            order = ("baseline", "candidate") if rep % 2 == 0 else ("candidate", "baseline")
            for variant in order:
                folder = output / f"case-{index}-rep-{rep}-{variant}"
                args = [str(KERNELS[variant]), *map(str, workload)]
                row = fair.execute(args, folder, time.perf_counter()+180)
                row.update(workload=index, repetition=rep, variant=variant)
                if row["status"] == "success":
                    row["result"] = json.loads((folder / "stdout.log").read_text())
                rows.append(row)
                dump(output / "samples.json", rows)
        print("kernel workload", index, "complete", flush=True)
    cells = []
    for index, workload in enumerate(protocol["kernel"]["workloads"]):
        selected = [r for r in rows if r["workload"] == index]
        assert len(selected) == 12 and all(r["status"] == "success" for r in selected)
        assert len({(r["result"]["candidates"], r["result"]["checksum"], json.dumps(r["result"]["search_state"],sort_keys=True)) for r in selected}) == 1
        pairs = []
        for rep in range(protocol["kernel"]["paired_repetitions"]):
            a, b = [next(r for r in selected if r["repetition"] == rep and r["variant"] == v) for v in ("baseline", "candidate")]
            pairs.append(dict(scan=b["result"]["scan_seconds"]/a["result"]["scan_seconds"],
                              wall=b["wall_seconds"]/a["wall_seconds"],
                              cpu=b["cpu_seconds"]/a["cpu_seconds"] if a["cpu_seconds"] and b["cpu_seconds"] else None,
                              rss=b["process_peak_rss_bytes"]/a["process_peak_rss_bytes"]))
        cells.append(dict(workload=workload, exact_candidates=selected[0]["result"]["candidates"], checksum=selected[0]["result"]["checksum"],search_state=selected[0]["result"]["search_state"],
                          pairs=pairs, median_ratio={k: statistics.median(p[k] for p in pairs if p[k] is not None)
                              if any(p[k] is not None for p in pairs) else None for k in ("scan", "wall", "cpu", "rss")},
                          medians={v: {k: statistics.median(r["result"]["scan_seconds"] if k == "scan_seconds" else r[k]
                              for r in selected if r["variant"] == v and r["repetition"] >= 0)
                              for k in ("scan_seconds", "wall_seconds", "process_peak_rss_bytes")} for v in ("baseline", "candidate")}))
    ratio = math.exp(statistics.mean(math.log(p["scan"]) for c in cells for p in c["pairs"]))
    summary = dict(cells=cells, scheduled=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                   scan_geometric_ratio=ratio, pass_gate=ratio <= .95 and all(c["median_ratio"]["scan"] <= 1.05 for c in cells))
    dump(output / "summary.json", summary)
    assert summary["pass_gate"], summary


def five():
    for variant, binary in (("baseline", BASE_BUILD / "aioi"), ("candidate", NEW_BUILD / "aioi")):
        command([sys.executable, ROOT / "benchmarks/generax/fair_compare.py", "--aioi", binary,
                 "--generax", DATA_ROOT / ".bench-deps/GeneRax-2.1.3/build-optimized/bin/generax",
                 "--suite", ROOT / "benchmarks/generax/fair_suite.json",
                 "--directory", BASE / ("five-" + variant), "--cache", BASE / ("cache-" + variant),
                 "--timing-epoch", "tree-search-20261025-" + variant, "--no-import"], "five-" + variant)


def audit():
    from conditions_verify import independent_sequence
    panels = {}
    for variant in ("baseline", "candidate"):
        panel = BASE / ("five-" + variant)
        command([sys.executable, ROOT / "benchmarks/generax/fair_compare_verify.py", "--directory", panel,
                 "--cache", BASE / ("cache-" + variant), "--output", BASE / ("verify-" + variant + ".json")], "verify-command-" + variant)
        panels[variant] = { (r["dataset"], r["method"], r["repetition"]): r for r in fair.read(panel / "results.json") }
    assert panels["baseline"].keys() == panels["candidate"].keys()
    checks = Counter()
    maximum = dict(independent_sequence=0., fresh_state=0.)
    replays = BASE / "replays"
    replays.mkdir(exist_ok=False)
    for key, before in panels["baseline"].items():
        after = panels["candidate"][key]
        assert before["status"] == after["status"]
        checks["same_status"] += 1
        if not key[1].startswith("aioi") or before["status"] not in ("success", "partial"):
            continue
        left, right = [Path(row["folder"]) for row in (before, after)]
        for suffix in ("gene_tree.nwk", "search.jsonl"):
            old, new = [(p / ("aioi." + suffix)).read_bytes() for p in (left, right)]
            if suffix == "search.jsonl":
                old = old.replace(b'"software_version":"0.1.6-dev"', b'"software_version":"0.1.7-dev"')
            assert old == new, (key, suffix)
            checks["exact_" + suffix] += 1
        a, b = [fair.read(p / "aioi.run.json") for p in (left, right)]
        for field in ("scores", "model", "search", "parameter_diagnostics"):
            assert a[field] == b[field], (key, field)
            number = lambda token: ("JSON-number", token)
            exact_a, exact_b = [json.loads((p / "aioi.run.json").read_text(), parse_float=number, parse_int=number) for p in (left, right)]
            assert exact_a[field] == exact_b[field], (key, field, "numeric tokens")
        checks["exact_scores_models_counters_diagnostics"] += 1
        tree = right / "aioi.gene_tree.nwk"
        error = abs(independent_sequence(b, tree)-b["scores"]["log_sequence"])
        maximum["independent_sequence"] = max(maximum["independent_sequence"], error)
        assert error < 1e-7, (key, error)
        checks["independent_SciPy_sequence"] += 1
        m = b["model"]
        rates = replays / (after["key"] + "-rates.json")
        dump(rates, {k: m["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")})
        args = [str(NEW_BUILD / "aioi"), "evaluate", "--parameter-mode", "fixed", "--datatype", "dna", "--model", "JC",
                "--species-tree", b["inputs"]["species_tree"]["path"], "--gene-tree", str(tree),
                "--alignment", b["inputs"]["alignment"]["path"], "--mapping", b["inputs"]["mapping"]["path"],
                "--reconciliation", m["reconciliation"], "--dtl-parameters", str(rates),
                "--origin", m["origin"]["mode"], "--ascertainment", m["ascertainment"]]
        if m["reconciliation"] == "DTLX":
            args += ["--x-rate", "fixed:" + format(m["eta"], ".17g")]
        replay = subprocess.run(args, capture_output=True, text=True, env=fair.ENV)
        receipt = dict(command=args, exit_code=replay.returncode, stdout=replay.stdout, stderr=replay.stderr)
        dump(replays / (after["key"] + ".json"), receipt)
        assert replay.returncode == 0, (key, replay.stderr)
        record = json.loads(replay.stdout)
        for field in ("log_sequence", "log_reconciliation", "objective_value"):
            error = abs(record["scores"][field]-b["scores"][field])
            maximum["fresh_state"] = max(maximum["fresh_state"], error)
            assert error < 1e-7, (key, field, error)
        checks["fresh_fixed_state_replay"] += 1
    dump(BASE / "equivalence.json", dict(checks=checks, maximum_absolute_error=maximum,
         note="Only software_version0.1.6-dev->0.1.7-dev normalized in trace; scientific numeric tokens, tree bytes, counters, diagnostics and model states compared exactly."))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("compile", "kernels", "validate-kernels", "five", "audit", "delivery", "complete", "exec"))
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    with (DATA_ROOT / "benchmarks/results/performance-adoption-20261022/execution.lock").open("a+") as shared:
        fcntl.flock(shared, fcntl.LOCK_EX)
        with (BASE / "execution.lock").open("a+") as local:
            fcntl.flock(local, fcntl.LOCK_EX)
            if args.stage == "exec":
                command(args.args[1:] if args.args[:1] == ["--"] else args.args, "exec-" + str(time.time_ns()))
            elif args.stage == "validate-kernels":
                command([CMAKE.with_name("ctest"), "--test-dir", NEW_BUILD, "--output-on-failure", "--parallel", "2"], "native-final-counter-tests")
                compile_kernels()
                kernels()
            elif args.stage == "delivery":
                from delivery import validate
                validate()
            elif args.stage == "complete":
                # Keep the dependent measurement/delivery series under one lock.
                compile_kernels()
                kernels()
                paths = subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard"], cwd=ROOT, text=True).splitlines()
                paths = [p for p in paths if p.startswith(("src/", "include/", "tests/")) or p == "CMakeLists.txt"]
                frozen = BASE / "kernel-product-source"
                frozen.mkdir(exist_ok=False)
                for relative in paths:
                    target = frozen / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / relative, target)
                dump(BASE / "kernel-product-source.json", {p: fair.sha(ROOT / p) for p in paths})
                for path in [ROOT / "CMakeLists.txt", *(ROOT / "src").rglob("*.cpp")]:
                    text = path.read_text()
                    updated = text.replace("0.1.6-dev", "0.1.7-dev")
                    if path.name == "CMakeLists.txt":
                        assert "project(aioi VERSION 0.1.6 LANGUAGES CXX)" in updated
                        updated = updated.replace("project(aioi VERSION 0.1.6 LANGUAGES CXX)", "project(aioi VERSION 0.1.7 LANGUAGES CXX)")
                    if updated != text:
                        path.write_text(updated)
                dependencies = [str(DATA_ROOT / ".bench-deps/dtlx-python"), str(DATA_ROOT / ".bench-deps/python")]
                os.environ["PYTHONPATH"] = ":".join(dependencies)
                sys.path[:0] = dependencies
                from delivery import validate
                validate()
                five()
                audit()
                from readout import main as readout
                readout()
            else:
                {"compile": compile_kernels, "kernels": kernels, "five": five, "audit": audit}[args.stage]()


if __name__ == "__main__":
    main()
