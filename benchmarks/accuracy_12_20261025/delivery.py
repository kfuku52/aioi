#!/usr/bin/env python3
"""Run the repository CMake/CTest delivery entrypoints on a frozen source state."""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("release", "safety"))
    parser.add_argument("output", type=Path)
    parser.add_argument("dependencies_root", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--expected-upstream", help="Stop before further checks if origin/main advances")
    parser.add_argument("--standing-suite", type=Path,
                        default=ROOT / "benchmarks/results/accuracy12-20261025-v1/standing/five-suite.json")
    args = parser.parse_args()

    def upstream_guard():
        if args.expected_upstream:
            actual = subprocess.check_output(["git", "ls-remote", "origin", "refs/heads/main"], cwd=ROOT, text=True).split()[0]
            if actual != args.expected_upstream:
                raise SystemExit("origin/main advanced: expected " + args.expected_upstream + ", actual " + actual + "; integrate before continuing delivery")

    upstream_guard()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    files = [ROOT / "CMakeLists.txt", ROOT / "dependencies.lock.json"]
    for folder in ("src", "include", "tests", "reference", "cmake", "schemas"):
        files += [p for p in (ROOT / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    frozen = {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(files))}
    (out / "source-manifest.json").write_text(json.dumps(frozen, indent=2) + "\n")
    cmake = args.dependencies_root.resolve() / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"
    build = out / "build"
    common = ["-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_BEAGLE_SOURCE_DIR=" +
              str(args.dependencies_root.resolve() / ".deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412")]
    environment = dict(os.environ)
    if args.phase == "safety":
        # Keep assertions and full instrumentation; avoid unoptimized sanitizer
        # runtime dominating the final integration checks.
        common += ["-DCMAKE_CXX_FLAGS_DEBUG=-g -O1"]
        environment.update(ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1",
                           UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    receipt = dict(status="incomplete", phase=args.phase, commands=[],
                   expected_upstream=args.expected_upstream, version=args.version,
                   source_manifest_sha256=sha(out / "source-manifest.json"),
                   driver_sha256=sha(Path(__file__)), python=sys.executable,
                   environment={k: environment[k] for k in ("PYTHONPATH", "ASAN_OPTIONS", "UBSAN_OPTIONS") if k in environment})

    def save():
        (out / "delivery.json").write_text(json.dumps(receipt, indent=2) + "\n")

    def run(name, command, env=environment):
        upstream_guard()
        assert all(sha(ROOT / name) == value for name, value in frozen.items()), "Product/test source changed during delivery"
        start = time.monotonic()
        with (out / (name + ".log")).open("x") as log:
            result = subprocess.run(list(map(str, command)), cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        receipt["commands"].append(dict(name=name, command=list(map(str, command)), exit_code=result.returncode,
                                        wall_seconds=time.monotonic() - start))
        save()
        print(name, result.returncode, flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)

    save()
    run("configure", [cmake, "-S", ROOT, "-B", build, "-DCMAKE_BUILD_TYPE=" + ("Debug" if args.phase == "safety" else "Release"),
         "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_ENABLE_SANITIZERS=" + ("ON" if args.phase == "safety" else "OFF"), *common])
    run("build", [cmake, "--build", build, "--parallel", "2"])
    run("native-tests", [cmake.with_name("ctest"), "--test-dir", build, "--output-on-failure", "--parallel", "2"])
    if args.phase == "release":
        run("install", [cmake, "--install", build, "--prefix", out / "install"])
        clean = {k: v for k, v in environment.items() if k not in ("PYTHONPATH", "DYLD_LIBRARY_PATH", "LD_LIBRARY_PATH", "LD_PRELOAD")}
        run("installed-version-contract", [cmake, "-DAIOI_EXECUTABLE=" + str(out / "install/bin/aioi"),
            "-DAIOI_EXPECTED_VERSION=" + args.version, "-P", ROOT / "tests/integration/version_contract.cmake"], clean)
        run("reference-configure", [cmake, "-S", ROOT, "-B", build, "-DAIOI_ENABLE_REFERENCE_TESTS=ON",
                                   "-DPython3_EXECUTABLE=" + sys.executable, *common])
        run("reference-build", [cmake, "--build", build, "--parallel", "2"])
        run("reference-tests", [cmake.with_name("ctest"), "--test-dir", build, "--output-on-failure", "--parallel", "2"])
        receipt["installed_binary_sha256"] = sha(out / "install/bin/aioi")
        run("five-standing", [sys.executable, ROOT / "benchmarks/generax/fair_compare.py",
            "--suite", args.standing_suite.resolve(), "--aioi", build / "aioi", "--generax",
            args.dependencies_root.resolve() / ".bench-deps/GeneRax-2.1.3/build-optimized/bin/generax",
            "--cache", out / "five-cache", "--directory", out / "five-standing", "--no-import"])
    assert all(sha(ROOT / name) == value for name, value in frozen.items())
    receipt.update(status="pass", binary_sha256=sha(build / "aioi"))
    save()


if __name__ == "__main__":
    main()
