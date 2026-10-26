#!/usr/bin/env python3
"""Validate a versioned traversal-only increment against its published parent.

Run under the shared run_serial.py gateway. Existing CMake/CTest delivery gates,
exact IEEE profiles, paired kernels/CLI and the unchanged five-method panel are
kept separate. Every output directory must be new; failures remain inspectable.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use the shared execution gateway"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--base", required=True)
    parser.add_argument("--beagle", required=True, type=Path)
    parser.add_argument("--generax", required=True, type=Path)
    parser.add_argument("--cmake", required=True, type=Path)
    args = parser.parse_args()
    assert sys.platform == "darwin", "Use the native Linux safety entrypoint on Linux"
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    version = re.search(r"project\(aioi VERSION ([0-9.]+)", (ROOT / "CMakeLists.txt").read_text())[1] + "-dev"
    source = {str(p.relative_to(ROOT)): f.sha(p) for p in
              [ROOT / "CMakeLists.txt", *sorted((ROOT / "src").rglob("*.cpp")),
               *sorted((ROOT / "include").rglob("*.hpp"))]}
    receipt = dict(status="incomplete", base=args.base, version=version, source=source,
                   started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   driver_sha256=f.sha(Path(__file__)), commands=[], inputs=[])

    def save():
        f.dump(out / "receipt.json", receipt)

    def run(name, command, cwd=ROOT, environment=None):
        assert all(f.sha(ROOT / path) == expected for path, expected in source.items())
        command = list(map(str, command))
        print(name, flush=True)
        started = time.monotonic()
        with (out / (name + ".log")).open("x") as log:
            result = subprocess.run(command, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
        receipt["commands"].append(dict(name=name, argv=command, exit_code=result.returncode,
                                        wall_seconds=time.monotonic()-started,
                                        log_sha256=f.sha(out / (name + ".log"))))
        save()
        if result.returncode:
            raise RuntimeError("Delivery failed: " + name)

    save()
    # Copy input roles only. Historical engines, timings and outputs are not reused.
    for relative in ("benchmarks/results/inside-reuse-heldout", "benchmarks/results/generax-ml-heldout"):
        original, target = args.assets / relative, ROOT / relative
        assert not target.exists()
        paths = [original / "datasets.json", original / "input-sha256.json"]
        paths += [p for p in (original / "data").rglob("*") if p.is_file()]
        hashes = {}
        for path in sorted(paths):
            assert not path.is_symlink()
            local = path.relative_to(original)
            destination = target / local
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
            hashes[str(local)] = f.sha(path)
            assert f.sha(destination) == hashes[str(local)]
        receipt["inputs"].append(dict(directory=relative, files=hashes))
    bundle = ROOT / "aioi_codex_spec_v0.3.0"
    manifest = f.read(bundle / "manifest_sha256.json")["files"]
    assert all(f.sha(bundle / p) == h for p, h in manifest.items())
    for path in ["manifest_sha256.json", *manifest]:
        original = subprocess.check_output(["git", "show", args.base + ":aioi_codex_spec_v0.3.0/" + path], cwd=ROOT)
        assert (bundle / path).read_bytes() == original
    receipt["bundle"] = dict(files=len(manifest), manifest_sha256=f.sha(bundle / "manifest_sha256.json"))
    save()

    entry = ROOT / "benchmarks/large_aa_full_20261023/delivery.py"
    for phase in ("release", "scalar"):
        run(phase, [sys.executable, entry, phase, out / phase, "--beagle", args.beagle,
                    "--version", version, "--cmake", args.cmake,
                    "--ctest", args.cmake.with_name("ctest"), "--parallel", "4"])
    # Apple ASan does not support LeakSanitizer; all native tests retain ASan/UBSan.
    # The repository's strict Linux safety entrypoint and hosted CI are unchanged.
    safety = out / "safety/build"
    env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
               UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    receipt["safety_environment"] = {k: env[k] for k in ("ASAN_OPTIONS", "UBSAN_OPTIONS")}
    run("safety-configure", [args.cmake, "-S", ROOT, "-B", safety, "-DCMAKE_BUILD_TYPE=Debug",
        "-DCMAKE_CXX_FLAGS_DEBUG=-g -O1", "-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON",
        "-DAIOI_ENABLE_SANITIZERS=ON", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF",
        "-DAIOI_BEAGLE_SOURCE_DIR=" + str(args.beagle)], environment=env)
    run("safety-build", [args.cmake, "--build", safety, "--parallel", "4"], environment=env)
    run("safety-tests", [args.cmake.with_name("ctest"), "--test-dir", safety,
                         "--output-on-failure", "--parallel", "4"], environment=env)

    build, control = out / "release/build", out / "control"
    control.mkdir()
    baseline = subprocess.check_output(["git", "show", args.base + ":src/sequence/likelihood.cpp"], cwd=ROOT, text=True)
    old_version = re.search(r'"software_version\\?":\\?"([0-9.]+-dev)', baseline)
    assert old_version
    baseline = baseline.replace(old_version[1], version)
    (control / "likelihood.cpp").write_text(baseline)
    # Audit the complete isolated patch, including all four loop interchanges.
    import difflib
    patch = "".join(difflib.unified_diff(baseline.splitlines(True),
        (ROOT / "src/sequence/likelihood.cpp").read_text().splitlines(True),
        fromfile="a/src/sequence/likelihood.cpp", tofile="b/src/sequence/likelihood.cpp"))
    f.dump(out / "control.json", dict(base=args.base, same_version=version,
        baseline_source_sha256=f.sha(control / "likelihood.cpp"), exact_patch=patch))
    assert patch.count("@@") == 8 and len([line for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")]) == 5
    flags_text = (build / "CMakeFiles/aioi_core.dir/flags.make").read_text()
    flags = []
    for key in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"):
        flags += shlex.split(re.search(r"^" + key + r" = (.*)$", flags_text, re.M)[1])
    compiler = re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", (build / "CMakeCache.txt").read_text(), re.M)[1]
    run("control-compile", [compiler, *flags, "-c", control / "likelihood.cpp", "-o", control / "likelihood.o"], cwd=build)
    link = shlex.split((build / "CMakeFiles/aioi.dir/link.txt").read_text())
    link[link.index("-o") + 1] = str(control / "aioi")
    link.insert(next(i for i, v in enumerate(link) if v.endswith("libaioi_core.a")), str(control / "likelihood.o"))
    link.append("-Wl,-map," + str(control / "link.map"))
    run("control-link", link, cwd=build)
    link_map = (control / "link.map").read_text()
    assert str(control / "likelihood.o") in link_map
    assert not re.search(r"libaioi_core\.a(?:\[\d+\])?\(likelihood\.cpp\.o\)", link_map)
    (out / "lib").symlink_to(build / "lib", target_is_directory=True)
    receipt["engines"] = {v: f.engine(p) for v, p in [("baseline", control / "aioi"), ("candidate", build / "aioi")]}
    assert receipt["engines"]["baseline"]["libraries"] == receipt["engines"]["candidate"]["libraries"]
    for name in ("baseline", "candidate"):
        directory = out / "variants" / name
        directory.mkdir(parents=True)
        command = [compiler, *flags, HERE / "sequence_driver.cpp"]
        if name == "baseline":
            command.append(control / "likelihood.o")
        command += [build / "libaioi_core.a", build / "lib/libhmsbeagle.1.dylib",
                    "-Wl,-rpath," + str(build / "lib"), "-o", directory / "sequence_driver"]
        run(name + "-driver", command, cwd=build)
    pairs = [sys.executable, HERE / "kernel_pairs.py", "--artifacts", out,
             "--variants", "candidate", "--directory"]
    run("profile-audit", [*pairs, out / "profile-audit", "audit"])
    assert not f.read(out / "profile-audit/summary.json")["failures"]
    run("kernel-pairs", [*pairs, out / "kernel-pairs", "measure"])
    run("standing-cli", [sys.executable, HERE / "cli_pairs.py", "--baseline", control / "aioi",
                         "--aioi", build / "aioi", "--directory", out / "standing-cli"])
    run("supplemental-cli", [sys.executable, HERE / "supplemental_cli.py", "--baseline", control / "aioi",
                             "--aioi", build / "aioi", "--directory", out / "supplemental-cli"])
    kernels, standing, supplemental = [f.read(out / name / "summary.json") for name in
                                       ("kernel-pairs", "standing-cli", "supplemental-cli")]
    gates = dict(exact_profiles=True,
        kernels_exact=all(r["pairs"] == 7 and not r["differences"] for r in kernels),
        kernel_gain=any(r["median_ratio"] <= .95 and r["median_cpu_ratio"] < 1 for r in kernels),
        kernel_memory=all(r["median_rss_ratio"] <= 1.10 for r in kernels),
        standing=all(r["pairs"] == 7 and not r["differences"] and r["median_ratio"] <= 1.03 for r in standing),
        supplemental=all(r["equivalent_measured_pairs"] == 7 and not r["differences"]
                         and r["median_ratios"]["wall"] <= 1.03 and r["median_ratios"]["rss"] <= 1.10
                         for r in supplemental["summaries"]))
    receipt["performance_gates"] = gates
    save()
    suite = f.read(ROOT / "benchmarks/sequence_performance_20261026/five_suite.json")
    suite.update(description="Traversal locality delivery; unchanged standing scope, all five methods.",
                 timing_epoch="traversal-locality-20261026-" + version)
    f.dump(out / "five-suite.json", suite)
    run("five-method", [sys.executable, ROOT / "benchmarks/generax/fair_compare.py",
        "--suite", out / "five-suite.json", "--aioi", build / "aioi", "--generax", args.generax,
        "--directory", out / "five", "--cache", out / "five-cache", "--no-import"])
    run("five-audit", [sys.executable, ROOT / "benchmarks/sequence_performance_20261026/verify_five.py",
        "--panel", out / "five", "--output", out / "five-audit.json"])
    assert f.read(out / "five-audit.json")["all_inferences_success"]
    receipt.update(status="pass" if all(gates.values()) else "rejected-performance-gates",
                   completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    save()
    if not all(gates.values()):
        raise SystemExit("Performance gates failed; preserve all outcomes")


if __name__ == "__main__":
    main()
