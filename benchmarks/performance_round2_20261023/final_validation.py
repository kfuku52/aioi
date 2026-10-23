#!/usr/bin/env python3
"""Freeze the selected source and validate Release/reference or consistent ASan."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "benchmarks/results/performance-round2-20261023"
HERE = Path(__file__).resolve().parent
CMAKE = ROOT / ".tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake"
BEAGLE = ROOT / ".deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("working", "clean"))
    parser.add_argument("mode", choices=("release", "sanitize"))
    args = parser.parse_args()
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    source = OUT / ("final-" + args.source + "-source")
    if not source.exists():
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        source.mkdir()
        if args.source == "working":
            manifest = json.loads((OUT / "source-manifest.json").read_text())
            for relative in manifest:
                target = source / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(OUT / "baseline-source" / relative, target)
        else:
            archive = subprocess.check_output(["git", "archive", head], cwd=ROOT)
            with tarfile.open(fileobj=io.BytesIO(archive)) as files:
                files.extractall(source, filter="data")
        selection = json.loads((HERE / "selection.json").read_text())
        for relative in selection["commit_patches" if args.source == "clean" else "patches"]:
            subprocess.run(["git", "--git-dir=" + str(ROOT / ".git"),
                "--work-tree=" + str(source), "apply", str(HERE / relative)],
                cwd=source, check=True)
        shutil.copy2(ROOT / "tests/unit/sequence_transaction_tests.cpp",
                     source / "tests/unit/sequence_transaction_tests.cpp")
        cmake = source / "CMakeLists.txt"
        text = cmake.read_text()
        anchor = "    add_test(NAME sequence_branch_correctness COMMAND aioi_sequence_branch_tests)\n"
        assert text.count(anchor) == 1
        text = text.replace(anchor, anchor +
            "    add_executable(aioi_sequence_transaction_tests tests/unit/sequence_transaction_tests.cpp)\n"
            "    target_link_libraries(aioi_sequence_transaction_tests PRIVATE aioi_core)\n"
            "    add_test(NAME sequence_transaction_recovery COMMAND aioi_sequence_transaction_tests)\n")
        cmake.write_text(text)
        if args.source == "working":
            differences = [p for p in manifest if digest(source / p) != digest(ROOT / p)]
            assert not differences, "Working source differs from the frozen baseline plus selected patches: " + repr(differences)
        dump(OUT / ("final-" + args.source + "-source.json"),
             {str(p.relative_to(source)): digest(p) for p in sorted(source.rglob("*")) if p.is_file()})
        assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == head
        dump(OUT / ("final-" + args.source + "-selection.json"), dict(git_head=head,
            selection=selection, selection_sha256=digest(HERE / "selection.json")))
    frozen = json.loads((OUT / ("final-" + args.source + "-source.json")).read_text())
    assert all(digest(source / p) == value for p, value in frozen.items())
    build = OUT / ("final-" + args.source + "-" + args.mode)
    receipt = build.with_suffix(".json")
    assert not receipt.exists(), "Preserve previous final validation receipt"
    sanitizer = args.mode == "sanitize"
    config = [str(CMAKE), "-S", str(source), "-B", str(build),
        "-DCMAKE_BUILD_TYPE=" + ("RelWithDebInfo" if sanitizer else "Release"),
        "-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON",
        "-DAIOI_BEAGLE_SOURCE_DIR=" + str(BEAGLE),
        "-DAIOI_ENABLE_REFERENCE_TESTS=" + ("OFF" if sanitizer else "ON")]
    if sanitizer:
        config += ["-DAIOI_ENABLE_SANITIZERS=ON", "-DCMAKE_CXX_FLAGS_RELWITHDEBINFO=-O1 -g -DNDEBUG",
                   "-DCMAKE_C_FLAGS_RELWITHDEBINFO=-O1 -g -DNDEBUG"]
    else:
        config += ["-DPython3_EXECUTABLE=" + sys.executable]
    tests = [str(CMAKE.with_name("ctest")), "--test-dir", str(build), "--output-on-failure"]
    if sanitizer:
        tests += ["-R", "model_correctness|aa_correctness|sequence_.*|root_stream_correctness|spr_stream_correctness|perturb_correctness|positive_recipients_correctness|candidate_dp_correctness|reconciliation_reuse_correctness|directional_root_correctness|lu_batch_correctness|rate_reuse_correctness|reconciliation_gradient"]
    commands = [config, [str(CMAKE), "--build", str(build), "--parallel", "2"], tests]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / ".bench-deps/dtlx-python") + ":" + str(ROOT / ".bench-deps/python")
    if sanitizer:
        env.update(ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    rows = []
    for name, command in zip(("configure", "build", "ctest"), commands):
        start = time.monotonic()
        with (OUT / (build.name + "-" + name + ".log")).open("w") as log:
            result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        rows.append(dict(command=command, exit_code=result.returncode, wall_seconds=time.monotonic() - start))
        dump(receipt, dict(source_manifest=str(OUT / ("final-" + args.source + "-source.json")),
            status="pass" if len(rows) == 3 and not result.returncode else "incomplete", commands=rows,
            sanitizer_options={key: env.get(key) for key in ("ASAN_OPTIONS", "UBSAN_OPTIONS")}))
        print(args.source, args.mode, name, result.returncode, flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        assert all(digest(source / p) == value for p, value in frozen.items())


if __name__ == "__main__":
    main()
