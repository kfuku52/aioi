"""Numerical checks of the two study binaries and the retained release."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from roots import tiny
from speed import run

p = argparse.ArgumentParser()
for name in ("base", "sanitizer", "work"):
    p.add_argument(name, type=Path)
args = p.parse_args()
HERE = Path(__file__).resolve().parent
repo = HERE.parents[1]
w = args.work.resolve()
b = args.base.resolve()
s = args.sanitizer.resolve()
os.environ.update(
    ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
    UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1",
)
result = {}


def check(cmd, cwd=None):
    proc = subprocess.run(
        cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    if proc.returncode:
        raise RuntimeError(str(cmd) + "\n" + proc.stdout[-2400:])
    return proc.stdout[-300:]


with TemporaryDirectory(dir=w) as td:
    folder = Path(td)
    (folder / "lib").symlink_to(s / "lib", target_is_directory=True)
    compiler = [
        "c++",
        "-std=c++20",
        "-g",
        "-O1",
        "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer",
        "-DAIOI_ENABLE_COMPACT_TIPS=1",
        "-DAIOI_NATIVE_AVX20_ENABLED=0",
        "-I" + str(repo / "include"),
    ]
    libs = [
        s / "libaioi_core.a",
        s / "lib/libhmsbeagle.1.dylib",
        "-Wl,-rpath," + str(s / "lib"),
    ]
    check(
        [*compiler, HERE / "profile_score.cpp", *libs, "-o", folder / "profile_score"]
    )
    result["sanitized_root_oracle"] = tiny(
        SimpleNamespace(work=folder, server=folder / "profile_score")
    )
    check([*compiler, "-c", w / "seed/analysis.cpp", "-o", folder / "analysis.o"])
    check(
        [
            *compiler,
            s / "CMakeFiles/aioi.dir/src/cli/main.cpp.o",
            folder / "analysis.o",
            *libs,
            "-o",
            folder / "aioi",
        ]
    )
    row = next(
        r
        for r in json.loads((b.parent / "five-standing/results.json").read_text())
        if r["method"] == "aioi_DTLX"
    )
    for label, opts in (("normal", []), ("partial", [("--max-evaluations", "300")])):
        ref = run(row, s / "aioi", folder, opts)
        trial = run(row, folder / "aioi", folder, opts)
        assert all(ref[k] == trial[k] for k in ("science", "trace", "tree", "logical"))
        assert trial["measurement"]["exit_code"] == (0 if label == "normal" else 6)
        result["sanitized_seed_" + label] = {
            "exit": trial["measurement"]["exit_code"],
            "logical": trial["logical"],
            "matching": True,
        }
    for label, build in (("release", b), ("asan_ubsan", s)):
        result[label] = {
            test: check([build / ("aioi_" + test + "_tests")], folder)
            for test in (
                "root_stream",
                "directional_root",
                "candidate_selection",
                "history",
            )
        }
    result["event_count_reference"] = check(
        [sys.executable, repo / "benchmarks/generax/event_counts_tests.py"], folder
    )
bundle = repo / "aioi_codex_spec_v0.3.0"
files = json.loads((bundle / "manifest_sha256.json").read_text())["files"]
assert all(
    hashlib.sha256((bundle / name).read_bytes()).hexdigest() == sha
    for name, sha in files.items()
)
result["specification_hashes"] = len(files)
(w / "specific-checks.json").write_text(json.dumps(result, indent=2) + "\n")
