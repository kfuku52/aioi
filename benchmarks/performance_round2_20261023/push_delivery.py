#!/usr/bin/env python3
"""CMake/CTest delivery gates and a fresh all-five refresh of the merged source."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
ARGS = argparse.ArgumentParser(description=__doc__)
ARGS.add_argument("--directory", required=True, type=Path)
ARGS.add_argument("--version", required=True)
CONFIG = ARGS.parse_args()
OUT = CONFIG.directory.resolve()
SOURCE = OUT / "source"
CMAKE = ROOT / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"
BEAGLE = ROOT / ".deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    assert sys.version_info >= (3, 12)
    receipt = OUT / "delivery.json"
    assert not receipt.exists(), "Preserve earlier delivery attempts"
    frozen = json.loads((OUT / "source-manifest.json").read_text())
    env = dict(os.environ, PYTHONPATH=str(ROOT / ".bench-deps/dtlx-python") + ":" + str(ROOT / ".bench-deps/python"))
    sanitizer = dict(env, ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1",
                     UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    rows = []

    def run(name, command, environment=env):
        assert all(sha(SOURCE / path) == digest for path, digest in frozen.items())
        print("delivery", name, flush=True)
        start = time.monotonic()
        with (OUT / (name + ".log")).open("w") as log:
            completed = subprocess.run(list(map(str, command)), cwd=ROOT, env=environment,
                                       stdout=log, stderr=subprocess.STDOUT)
        rows.append(dict(name=name, command=list(map(str, command)), exit_code=completed.returncode,
                         wall_seconds=time.monotonic() - start))
        dump(receipt, dict(status="incomplete", source_manifest_sha256=sha(OUT / "source-manifest.json"),
                          driver_sha256=sha(Path(__file__)), commands=rows))
        print(name, completed.returncode, flush=True)
        if completed.returncode:
            raise SystemExit(completed.returncode)

    common = ["-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_BEAGLE_SOURCE_DIR=" + str(BEAGLE)]
    release, safety = OUT / "release", OUT / "sanitize"
    run("native-configure", [CMAKE, "-S", SOURCE, "-B", release, "-DCMAKE_BUILD_TYPE=Release",
        "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", *common])
    run("native-build", [CMAKE, "--build", release, "--parallel", "2"])
    run("native-ctest", [CMAKE.with_name("ctest"), "--test-dir", release, "--output-on-failure", "--parallel", "2"])
    run("native-install", [CMAKE, "--install", release, "--prefix", OUT / "install"])
    run("installed-version", [OUT / "install/bin/aioi", "--version"])
    clean_loader = {k: v for k, v in env.items() if k not in ("PYTHONPATH", "DYLD_LIBRARY_PATH", "LD_LIBRARY_PATH", "LD_PRELOAD")}
    run("installed-version-contract", [CMAKE, "-DAIOI_EXECUTABLE=" + str(OUT / "install/bin/aioi"),
        "-DAIOI_EXPECTED_VERSION=" + CONFIG.version, "-P", SOURCE / "tests/integration/version_contract.cmake"], clean_loader)
    run("reference-configure", [CMAKE, "-S", SOURCE, "-B", release, "-DCMAKE_BUILD_TYPE=Release",
        "-DAIOI_ENABLE_REFERENCE_TESTS=ON", "-DPython3_EXECUTABLE=" + sys.executable, *common])
    run("reference-build", [CMAKE, "--build", release, "--parallel", "2"])
    run("reference-ctest", [CMAKE.with_name("ctest"), "--test-dir", release, "--output-on-failure", "--parallel", "2"])
    run("safety-configure", [CMAKE, "-S", SOURCE, "-B", safety, "-DCMAKE_BUILD_TYPE=Debug",
        "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_ENABLE_SANITIZERS=ON", *common])
    run("safety-build", [CMAKE, "--build", safety, "--parallel", "2"], sanitizer)
    run("safety-ctest", [CMAKE.with_name("ctest"), "--test-dir", safety, "--output-on-failure", "--parallel", "2"], sanitizer)
    for name in ("standing", "aa"):
        original = ROOT / "benchmarks/performance_round2_20261023" / ("fair_" + name + "_suite.json")
        suite = json.loads(original.read_text())
        suite["timing_epoch"] = "performance-round2-push-20261023-" + name + "-" + CONFIG.version
        suite["description"] = "Requested push: fixed published base plus the three selected improvements; " + suite["description"]
        path = OUT / ("fair-" + name + "-suite.json")
        dump(path, suite)
        run("five-" + name, [sys.executable, ROOT / "benchmarks/generax/fair_compare.py",
            "--suite", path, "--aioi", release / "aioi", "--directory", OUT / ("five-" + name),
            "--cache", OUT / ("five-cache-" + name), "--no-import"])
    # Reuse the recorded independent audit implementation without altering its
    # historical source. Its integrity alias now denotes this delivery source.
    alias = OUT / "baseline-source"
    assert not alias.exists()
    alias.symlink_to(SOURCE, target_is_directory=True)
    auditor = ROOT / "benchmarks/performance_round2_20261023/audit.py"
    spec = importlib.util.spec_from_file_location("round2_delivery_audit", auditor)
    module = importlib.util.module_from_spec(spec)
    # The audit runs in this process, outside the per-command environment.
    sys.path[:0] = env["PYTHONPATH"].split(os.pathsep)
    spec.loader.exec_module(module)
    module.ROOT, module.OUT = SOURCE, OUT
    dump(OUT / "audit-bindings.json", dict(auditor_sha256=sha(auditor), wrapper_sha256=sha(Path(__file__)),
        schema_root=str(SOURCE), output_root=str(OUT), integrity_alias=str(alias),
        integrity_scope="Frozen proposed delivery source, not a timed control"))
    module.main()
    assert all(sha(SOURCE / path) == digest for path, digest in frozen.items())
    dump(receipt, dict(status="pass", source_manifest_sha256=sha(OUT / "source-manifest.json"),
        driver_sha256=sha(Path(__file__)), commands=rows, binary_sha256=sha(release / "aioi"),
        installed_binary_sha256=sha(OUT / "install/bin/aioi"),
        sanitizer_options={k: sanitizer[k] for k in ("ASAN_OPTIONS", "UBSAN_OPTIONS")},
        audit= json.loads((OUT / "five-audit.json").read_text())))


if __name__ == "__main__":
    main()
