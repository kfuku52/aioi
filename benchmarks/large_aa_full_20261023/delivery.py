#!/usr/bin/env python3
"""Run the current CMake/CTest delivery contract on an immutable integration source.

Use separate, absent output directories for release, safety and scalar. Inference
timing and its independent audit follow these checks, without overlapping builds.
The dependency source and reference interpreter are explicit development inputs.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    paths = [ROOT / "CMakeLists.txt", ROOT / "dependencies.lock.json"]
    for name in ("src", "include", "cmake", "tests", "reference", "schemas"):
        paths.extend(p for p in (ROOT / name).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("release", "safety", "scalar"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--beagle", required=True, type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--cmake", default="cmake")
    parser.add_argument("--ctest", default="ctest")
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--cxx-flags", default="")
    args = parser.parse_args()
    assert args.parallel > 0
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    frozen = inventory()
    env = dict(os.environ)
    for name in ("LD_LIBRARY_PATH", "LD_PRELOAD", "DYLD_LIBRARY_PATH"):
        env.pop(name, None)
    if args.phase == "safety":
        env.update(ASAN_OPTIONS="detect_leaks=1:halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    receipt = dict(status="incomplete", phase=args.phase, version=args.version,
                   driver_sha256=sha(Path(__file__)), source=frozen,
                   python=sys.executable, node=os.uname().nodename,
                   environment={k: env[k] for k in ("ASAN_OPTIONS", "UBSAN_OPTIONS") if k in env},
                   commands=[])

    def save():
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    def run(name, command):
        assert inventory() == frozen, "Source changed during delivery"
        command = list(map(str, command))
        started = time.monotonic()
        with (out / (name + ".log")).open("x") as log:
            result = subprocess.run(command, env=env, cwd=ROOT, stdout=log,
                                    stderr=subprocess.STDOUT)
        receipt["commands"].append(dict(name=name, argv=command,
                                        exit_code=result.returncode,
                                        wall_seconds=time.monotonic() - started))
        save()
        print(name, result.returncode, flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)

    save()
    build = out / "build"
    safety = args.phase == "safety"
    common = ["-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON",
              "-DAIOI_BEAGLE_SOURCE_DIR=" + str(args.beagle.resolve()),
              "-DCMAKE_CXX_FLAGS=" + args.cxx_flags,
              "-DAIOI_ENABLE_REFERENCE_TESTS=OFF",
              "-DAIOI_ENABLE_SANITIZERS=" + ("ON" if safety else "OFF"),
              "-DAIOI_ENABLE_CPU_SIMD=" + ("OFF" if args.phase == "scalar" else "ON")]
    if safety:
        common.append("-DCMAKE_CXX_FLAGS_DEBUG=-g -O1")
    run("configure", [args.cmake, "-S", ROOT, "-B", build,
                      "-DCMAKE_BUILD_TYPE=" + ("Debug" if safety else "Release"), *common])
    run("build", [args.cmake, "--build", build, "--parallel", args.parallel])
    run("native-tests", [args.ctest, "--test-dir", build, "--output-on-failure",
                         "--parallel", args.parallel])
    if not safety:
        run("install", [args.cmake, "--install", build, "--prefix", out / "install"])
        run("installed-version-contract", [args.cmake,
            "-DAIOI_EXECUTABLE=" + str(out / "install/bin/aioi"),
            "-DAIOI_EXPECTED_VERSION=" + args.version, "-P",
            ROOT / "tests/integration/version_contract.cmake"])
    if args.phase == "release":
        run("reference-configure", [args.cmake, "-S", ROOT, "-B", build,
            "-DAIOI_ENABLE_REFERENCE_TESTS=ON", "-DPython3_EXECUTABLE=" + sys.executable])
        run("reference-build", [args.cmake, "--build", build, "--parallel", args.parallel])
        run("reference-tests", [args.ctest, "--test-dir", build,
                               "--output-on-failure", "--parallel", args.parallel])
    assert inventory() == frozen
    receipt.update(status="pass", binary_sha256=sha(build / "aioi"),
                   completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    save()


if __name__ == "__main__":
    main()
