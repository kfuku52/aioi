#!/usr/bin/env python3
"""Versioned AA-transition delivery, matched control and standing comparison.

Run through the shared run_serial.py gateway. Assets are preserved local input
fixtures; development Python packages are never native runtime dependencies.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import runpy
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
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use the shared run_serial.py gateway"
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--beagle", type=Path, required=True)
    p.add_argument("--generax", type=Path, required=True)
    p.add_argument("--cmake", required=True)
    p.add_argument("--ctest", required=True)
    p.add_argument("--require-current-main", action="store_true", help="For publication preparation, stop when the destination main advances")
    p.add_argument("--reuse-inputs", action="store_true", help="Reuse only byte-identical prepared input fixtures")
    p.add_argument("--resume-controls", action="store_true", help="Resume only after all checks passed, before any timing; verify exact source and binaries")
    a = p.parse_args()
    if sys.platform != "darwin":
        p.error("This timing wrapper uses the validated macOS collector; run the repository safety entrypoint separately on Linux")
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()

    def remote_unchanged():
        if not a.require_current_main:
            return
        remote = subprocess.check_output(["git", "ls-remote", "origin", "refs/heads/main"], cwd=ROOT, text=True).split()[0]
        assert remote == base, "Main advanced; integrate its published source before versioned validation"

    remote_unchanged()
    out = a.output.resolve()
    if not a.resume_controls:
        out.mkdir(parents=True, exist_ok=False)
    version = re.search(r"project\(aioi VERSION ([0-9.]+)", (ROOT / "CMakeLists.txt").read_text())[1] + "-dev"
    receipt = dict(status="incomplete", base_commit=base, version=version,
                   started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   driver_sha256=f.sha(Path(__file__)), commands=[], inputs=[],
                   adoption_gate="Both AA wall medians <=0.95; each DNA wall median <=1.05; each peak-RSS median <=1.10; every planned command succeeds and every paired scientific output is exact.")

    if a.resume_controls:
        receipt = f.read(out / "receipt.json")
        assert receipt["status"] == "incomplete" and receipt["base_commit"] == base and receipt["version"] == version
        assert not (out / "cli").exists() and not (out / "five").exists(), "Never replace timing attempts"
        commands = {row["name"]: row for row in receipt["commands"]}
        assert all(commands[name]["exit_code"] == 0 for name in
                   ("release", "scalar", "safety-configure", "safety-build", "safety-tests", "control-compile", "control-link"))
        inventory = runpy.run_path(str(ROOT / "benchmarks/large_aa_full_20261023/delivery.py"))["inventory"]()
        for phase in ("release", "scalar"):
            checked = f.read(out / phase / "receipt.json")
            assert checked["status"] == "pass" and checked["source"] == inventory
            assert f.sha(out / phase / "build/aioi") == checked["binary_sha256"]
        for copied in receipt["inputs"]:
            assert all(f.sha(ROOT / copied["directory"] / path) == expected for path, expected in copied["files"].items())
        with (out / "retained-preflight-attempt.json").open("x") as record:
            json.dump(receipt, record, indent=2)
            record.write("\n")
        receipt["retained_preflight_failure"] = dict(
            scope="Before first timing; native/reference/scalar/sanitizer checks already passed",
            error="Baseline collector could not resolve @rpath/libhmsbeagle.1.dylib outside the build tree",
            fix="Expose the same immutable build/lib directory through output/lib; no loader environment override, source or binary change",
            original_driver_sha256=receipt["driver_sha256"],
            original_receipt_sha256=f.sha(out / "retained-preflight-attempt.json"))
        receipt["driver_sha256"] = f.sha(Path(__file__))

    def save():
        f.dump(out / "receipt.json", receipt)

    def run(name, command, cwd=ROOT, environment=None):
        remote_unchanged()
        command = list(map(str, command))
        print("delivery", name, flush=True)
        started = time.monotonic()
        with (out / (name + ".log")).open("x") as log:
            result = subprocess.run(command, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
        receipt["commands"].append(dict(name=name, argv=command, exit_code=result.returncode,
                                        wall_seconds=time.monotonic()-started,
                                        log_sha256=f.sha(out / (name + ".log"))))
        save()
        if result.returncode:
            raise RuntimeError("Failed delivery command: " + name)

    receipt["helper_sha256"] = {str(path.relative_to(ROOT)): f.sha(path) for path in
        (HERE / "delivery.py", HERE / "cli_pairs.py", HERE / "verify.py", HERE / "readout.py",
         ROOT / "benchmarks/large_aa_full_20261023/delivery.py",
         ROOT / "benchmarks/generax/fair_compare.py", ROOT / "benchmarks/generax/fair_compare_verify.py")}
    save()
    if not a.resume_controls:
        # Copy only immutable input roles, never old timings, caches or output trees.
        sources = (("benchmarks/results/inside-reuse-heldout", ("data",)),
                   ("benchmarks/results/generax-ml-heldout", ("data",)),
                   ("benchmarks/results/performance-adoption-20261022/fresh-aa", ("taxa8", "taxa16")))
        for relative, directories in sources:
            source, target = a.assets.resolve() / relative, ROOT / relative
            existing = target.exists()
            assert not existing or a.reuse_inputs, "Preserve existing inputs; choose a clean checkout or verify with --reuse-inputs"
            paths = [source / "datasets.json", source / "input-sha256.json"]
            for directory in directories:
                paths.extend(x for x in (source / directory).rglob("*") if x.is_file())
            files = {}
            for path in sorted(paths):
                rel = path.relative_to(source)
                assert not path.is_symlink()
                expected = f.sha(path)
                destination = target / rel
                destination.parent.mkdir(parents=True, exist_ok=True)
                if existing:
                    assert destination.is_file() and not destination.is_symlink() and f.sha(destination) == expected
                else:
                    shutil.copyfile(path, destination)
                assert f.sha(path) == f.sha(destination) == expected
                files[str(rel)] = expected
            receipt["inputs"].append(dict(directory=relative, files=files))
            save()
        suite = f.read(ROOT / "benchmarks/generax/fair_suite.json")
        suite["timing_epoch"] = "aa-transition-" + version + "-20261026-v1"
        f.dump(out / "fair_suite.json", suite)
        data = f.datasets(suite)
        assert len(data) == 112 and len({d["family"] for d in data}) == 20
        bundle = ROOT / "aioi_codex_spec_v0.3.0"
        files = f.read(bundle / "manifest_sha256.json")["files"]
        assert all(f.sha(bundle / path) == expected for path, expected in files.items())
        receipt["bundle"] = dict(files=len(files), manifest_sha256=f.sha(bundle / "manifest_sha256.json"))
        save()

        entrypoint = ROOT / "benchmarks/large_aa_full_20261023/delivery.py"
        for phase in ("release", "scalar"):
            run(phase, [sys.executable, entrypoint, phase, out / phase, "--beagle", a.beagle,
                        "--version", version, "--cmake", a.cmake, "--ctest", a.ctest, "--parallel", "4"])
        # Apple ASan has no LeakSanitizer. Run every native CTest with ASan/UBSan;
        # the strict Linux safety entrypoint remains a separate platform check.
        safety = out / "safety/build"
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
        receipt["safety_environment"] = {k: env[k] for k in ("ASAN_OPTIONS", "UBSAN_OPTIONS")}
        run("safety-configure", [a.cmake, "-S", ROOT, "-B", safety, "-DCMAKE_BUILD_TYPE=Debug",
            "-DCMAKE_CXX_FLAGS_DEBUG=-g -O1", "-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON",
            "-DAIOI_ENABLE_CPU_SIMD=ON", "-DAIOI_ENABLE_SANITIZERS=ON",
            "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_BEAGLE_SOURCE_DIR=" + str(a.beagle.resolve())], environment=env)
        run("safety-build", [a.cmake, "--build", safety, "--parallel", "4"], environment=env)
        run("safety-tests", [a.ctest, "--test-dir", safety, "--output-on-failure", "--parallel", "4"], environment=env)

    build, control = out / "release/build", out / "control"
    control.mkdir(exist_ok=a.resume_controls)
    source = (ROOT / "src/sequence/likelihood.cpp").read_text()
    start = source.index("    // Share the already rounded first spectral product across columns")
    end = source.index("    std::array<double,4> small_decay", start)
    removed = source[start:end]
    assert removed.count("if(states==20)") == 1 and len(removed.splitlines()) == 17
    if a.resume_controls:
        assert (control / "likelihood.cpp").read_text() == source[:start] + source[end:]
    else:
        (control / "likelihood.cpp").write_text(source[:start] + source[end:])
    flags_text = (build / "CMakeFiles/aioi_core.dir/flags.make").read_text()
    flags = []
    for key in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"):
        flags.extend(shlex.split(re.search(r"^" + key + r" = (.*)$", flags_text, re.M)[1]))
    cache = (build / "CMakeCache.txt").read_text()
    compiler = re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", cache, re.M)[1]
    compile_command = [compiler, *flags, "-c", control / "likelihood.cpp", "-o", control / "likelihood.o"]
    if a.resume_controls:
        assert commands["control-compile"]["argv"] == list(map(str, compile_command))
    else:
        run("control-compile", compile_command, cwd=build)
    command = shlex.split((build / "CMakeFiles/aioi.dir/link.txt").read_text())
    command[command.index("-o") + 1] = str(control / "aioi")
    archive = next(i for i, v in enumerate(command) if v.endswith("libaioi_core.a"))
    command.insert(archive, str(control / "likelihood.o"))
    command.append("-Wl,-map," + str(control / "link.map"))
    if a.resume_controls:
        assert commands["control-link"]["argv"] == command
    else:
        run("control-link", command, cwd=build)
    link_map = (control / "link.map").read_text()
    assert str(control / "likelihood.o") in link_map
    assert not re.search(r"libaioi_core\.a(?:\[\d+\])?\(likelihood\.cpp\.o\)", link_map)
    (out / "lib").symlink_to(build / "lib", target_is_directory=True)
    receipt["collector_library_layout"] = dict(link=str(out / "lib"), target=str(build / "lib"))
    candidate, baseline = f.engine(build / "aioi"), f.engine(control / "aioi")
    assert candidate["libraries"] == baseline["libraries"]
    plugin_directories = {Path(path).parent for path in candidate["libraries"] if "libhmsbeagle" in path}
    plugins = {str(path.resolve()): f.sha(path) for directory in plugin_directories
               for path in directory.glob("libhmsbeagle-cpu*") if path.is_file()}
    assert plugins, "Record the dynamically loaded CPU plugin explicitly"
    receipt["cpu_plugin_inventory"] = plugins
    receipt["control"] = dict(candidate=candidate, baseline=baseline, removed_branch_lines=17,
                               control_source_sha256=f.sha(control / "likelihood.cpp"),
                               link_map_sha256=f.sha(control / "link.map"), source_matched=True)
    save()
    remote_unchanged()
    run("cli-pairs", [sys.executable, HERE / "cli_pairs.py", "--baseline", control / "aioi",
                       "--aioi", build / "aioi", "--directory", out / "cli"])
    summaries = f.read(out / "cli/summary.json")
    gates = []
    for row in summaries:
        ratios = row["paired_ratios"]
        wall_limit = .95 if row["cell"].startswith("AA-") else 1.05
        gates.append(dict(cell=row["cell"], series=row["series"], wall_limit=wall_limit,
                          pass_wall=ratios["wall_seconds"]["median"] <= wall_limit,
                          pass_memory=ratios["process_peak_rss_bytes"]["median"] <= 1.10))
    receipt["performance_gates"] = gates
    save()
    remote_unchanged()
    run("five-method", [sys.executable, ROOT / "benchmarks/generax/fair_compare.py", "--aioi", build / "aioi",
        "--generax", a.generax, "--suite", out / "fair_suite.json", "--directory", out / "five",
        "--cache", out / "five-cache", "--no-import"])
    run("five-audit", [sys.executable, ROOT / "benchmarks/generax/fair_compare_verify.py",
        "--directory", out / "five", "--cache", out / "five-cache", "--output", out / "five-audit.json"])
    run("sequence-audit", [sys.executable, HERE / "verify.py", "--directory", out])
    assert all(f.sha(ROOT / path) == expected for path, expected in receipt["helper_sha256"].items())
    for copied in receipt["inputs"]:
        assert all(f.sha(ROOT / copied["directory"] / path) == expected for path, expected in copied["files"].items())
    assert all(f.sha(Path(path)) == expected for path, expected in plugins.items())
    adopted = all(g["pass_wall"] and g["pass_memory"] for g in gates)
    receipt.update(status="pass" if adopted else "rejected-performance-gate",
                   completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    save()
    if not adopted:
        raise SystemExit("Performance gate failed; candidate rejected, every result preserved")


if __name__ == "__main__":
    main()
