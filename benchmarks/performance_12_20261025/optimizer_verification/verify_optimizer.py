#!/usr/bin/env python3
"""Compare P12 with the frozen current optimizer, under Release and sanitizers.

Run through the study's run_serial.py. Every attempt retains its exact sources,
commands, outputs and identities; this script performs no timings or core edits.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "benchmarks/results/performance-12-20261025"
COMPILER = Path("/Library/Developer/CommandLineTools/usr/bin/c++")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if os.environ.get("AIOI_PERF12_LOCK_HELD") != "1":
        raise SystemExit("Run through benchmarks/performance_12_20261025/run_serial.py")
    attempt = OUT / "optimizer-verification" / ("attempt-" + str(time.time_ns()))
    source = attempt / "source"
    source.mkdir(parents=True, exist_ok=False)
    sources = ["candidate.cpp", "baseline.cpp", "verification_driver.cpp"]
    for name in sources:
        shutil.copyfile(HERE / name, source / name)
    shutil.copyfile(Path(__file__), source / "verify_optimizer.py")
    header = OUT / "baseline-source/include/aioi/optimize.hpp"
    (source / "include/aioi").mkdir(parents=True)
    shutil.copyfile(header, source / "include/aioi/optimize.hpp")
    original = (OUT / "baseline-source/src/search/optimize.cpp").read_text()
    expected = original.replace("namespace aioi {", "namespace aioi_p09_baseline {\nusing aioi::VectorMaximum;using aioi::ScalarMaximum;", 1)
    if (source / "baseline.cpp").read_text() != expected:
        raise SystemExit("Oracle does not match the current frozen optimizer")
    flags_path = OUT / "baseline-build/CMakeFiles/aioi_core.dir/flags.make"
    settings = {}
    for line in flags_path.read_text().splitlines():
        if " = " in line:
            key, value = line.split(" = ", 1)
            settings[key] = shlex.split(value)
    common = settings["CXX_DEFINES"] + ["-I" + str(source / "include")] + settings["CXX_INCLUDES"] + settings["CXX_FLAGS"]
    record = dict(status="incomplete", attempt=str(attempt), script_sha256=sha(Path(__file__)),
                  compiler=str(COMPILER), compiler_version=subprocess.check_output([str(COMPILER), "--version"], text=True),
                  baseline_flags=str(flags_path), baseline_flags_sha256=sha(flags_path),
                  source_sha256={str(p.relative_to(source)): sha(p) for p in sorted(source.rglob("*")) if p.is_file()},
                  commands=[], results={})

    def save():
        (attempt / "result.json").write_text(json.dumps(record, indent=2) + "\n")

    def run(name, command, environment):
        row = dict(name=name, command=list(map(str, command)), environment={key: environment.get(key) for key in ("ASAN_OPTIONS", "UBSAN_OPTIONS")})
        with (attempt / (name + ".stdout.log")).open("w") as stdout, (attempt / (name + ".stderr.log")).open("w") as stderr:
            try:
                result = subprocess.run(row["command"], env=environment, cwd=attempt, stdout=stdout, stderr=stderr, timeout=300)
                row["exit_code"] = result.returncode
            except subprocess.TimeoutExpired:
                row["exit_code"] = None
                row["status"] = "timeout"
        row["stdout_sha256"] = sha(attempt / (name + ".stdout.log"))
        row["stderr_sha256"] = sha(attempt / (name + ".stderr.log"))
        record["commands"].append(row)
        save()
        if row["exit_code"] != 0:
            record["status"] = "failed"
            save()
            raise SystemExit("Failed command " + name + "; retained at " + str(attempt))
        return (attempt / (name + ".stdout.log")).read_text()

    for name in ("release", "sanitize"):
        flags = list(common)
        env = dict(os.environ)
        if name == "sanitize":
            flags = ["-O1" if flag == "-O3" else flag for flag in flags]
            flags += ["-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
            env.update(ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1",
                       UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
        binary = attempt / (name + "-verify")
        run(name + "-compile", [COMPILER, *flags, "-DVERIFY_BASELINE", *[source / item for item in sources], "-o", binary], env)
        result = json.loads(run(name + "-verify", [binary], env))
        if result.get("status") != "pass" or result.get("exact_trace_cases") != 720 or result.get("allocation_failure_cases", 0) <= 26:
            record["status"] = "failed-result-contract"
            save()
            raise SystemExit("Unexpected comparator denominator at " + str(attempt))
        record["results"][name] = dict(binary_sha256=sha(binary), **result)
        save()
        print(name, json.dumps(record["results"][name]), flush=True)
    record["cross_build_trace_digest_equal"] = record["results"]["release"]["digest"] == record["results"]["sanitize"]["digest"]
    record["status"] = "pass"
    save()
    print(json.dumps(dict(status=record["status"], result=str(attempt / "result.json"))), flush=True)


if __name__ == "__main__":
    main()
