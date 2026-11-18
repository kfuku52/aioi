"""Build the eight matched release variants against the same static archive on macOS."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASELINE = "11040f3"
PATCHES = dict(A="seed.patch", B="extinction.patch", C="zero-transfer.patch")


def build(base, work):
    if (
        hashlib.sha256((base / "aioi").read_bytes()).hexdigest()
        != "3b5f26a9e82279dde5388591ecf453a606e22e044fabc871634cea744c5b7cf3"
    ):
        raise ValueError("Expected the registered release")

    def compile_arm(arm):
        dest = work / "arms" / arm
        dest.mkdir(parents=True)
        (dest / "lib").symlink_to(base / "lib")
        paths = [
            "src/cli/analysis.cpp",
            "src/reconciliation/undated.cpp",
            "include/aioi/reconciliation.hpp",
        ]
        for path in paths:
            local = dest / path
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(
                subprocess.check_output(
                    ["git", "show", BASELINE + ":" + path], cwd=ROOT
                )
            )
        for factor in arm:
            if factor in PATCHES:
                subprocess.run(
                    ["patch", "-s", "-p1", "-i", HERE / PATCHES[factor]],
                    cwd=dest,
                    check=True,
                )
        objects = []
        for path in paths[:2]:
            obj = dest / (Path(path).stem + ".o")
            subprocess.run(
                [
                    "c++",
                    "-std=c++20",
                    "-O3",
                    "-DNDEBUG",
                    "-DAIOI_ENABLE_COMPACT_TIPS=1",
                    "-DAIOI_NATIVE_AVX20_ENABLED=0",
                    "-I" + str(dest / "include"),
                    "-I" + str(ROOT / "include"),
                    "-c",
                    dest / path,
                    "-o",
                    obj,
                ],
                check=True,
            )
            objects.append(obj)
        subprocess.run(
            [
                "c++",
                base / "CMakeFiles/aioi.dir/src/cli/main.cpp.o",
                *objects,
                base / "libaioi_core.a",
                base / "lib/libhmsbeagle.1.dylib",
                "-Wl,-rpath," + str(base / "lib"),
                "-o",
                dest / "aioi",
            ],
            check=True,
        )

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(compile_arm, ("base", "A", "B", "C", "AB", "AC", "BC", "ABC")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("release", type=Path)
    p.add_argument("work", type=Path)
    args = p.parse_args()
    build(args.release.resolve(), args.work.resolve())
