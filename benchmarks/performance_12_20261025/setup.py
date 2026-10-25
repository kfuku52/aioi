#!/usr/bin/env python3
"""Freeze published source and build/test a comparable native baseline."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("AIOI_BENCH_ASSETS", "/opt/benchmark/user/repos/aioi"))
OUT = ROOT / "benchmarks/results/performance-12-20261025"
CMAKE = ASSETS / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"
BEAGLE = ASSETS / ".deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1"
    OUT.mkdir(parents=True, exist_ok=False)
    source = OUT / "baseline-source"
    source.mkdir()
    archive = subprocess.check_output(["git", "archive", "2814e623f442e142275b6ba9ccd88cc2b7c87614"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        bundle.extractall(source)
    manifest = {str(p.relative_to(source)): sha(p) for p in sorted(source.rglob("*")) if p.is_file()}
    (OUT / "baseline-source-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    receipt = dict(base="2814e623f442e142275b6ba9ccd88cc2b7c87614", host=platform.platform(),
                   cpu=subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip(),
                   compiler=subprocess.check_output(["c++", "--version"], text=True), commands=[])
    build = OUT / "baseline-build"
    commands = [
        ("configure", [CMAKE, "-S", source, "-B", build, "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON",
          "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_BEAGLE_SOURCE_DIR=" + str(BEAGLE)]),
        ("build", [CMAKE, "--build", build, "--parallel", "2"]),
        ("ctest", [CMAKE.with_name("ctest"), "--test-dir", build, "--output-on-failure", "--parallel", "2"])]
    for name, command in commands:
        print(name, flush=True)
        started = time.monotonic()
        with (OUT / ("baseline-" + name + ".log")).open("w") as log:
            result = subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT)
        receipt["commands"].append(dict(name=name, command=list(map(str, command)), exit_code=result.returncode,
                                         wall_seconds=time.monotonic() - started))
        (OUT / "baseline.json").write_text(json.dumps(receipt, indent=2) + "\n")
        if result.returncode:
            raise SystemExit(result.returncode)
    receipt["binary_sha256"] = sha(build / "aioi")
    receipt["status"] = "pass"
    (OUT / "baseline.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("baseline passed", flush=True)

if __name__ == "__main__":
    main()
