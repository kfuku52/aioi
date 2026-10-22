#!/usr/bin/env python3
"""Build and canary the frozen edge-speed candidates on a Linux compute node."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["build", "canary"])
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--beagle", type=Path)
    args = parser.parse_args()
    base = args.base.resolve()
    source = base / "publication-invariant-source"
    build = base / "build"
    commands = []

    def run(command):
        command = list(map(str, command))
        commands.append(command)
        dump(base / (args.mode + "-commands.json"), commands)
        print(command, flush=True)
        subprocess.run(command, check=True)

    if args.mode == "build":
        if args.beagle is None:
            parser.error("build requires --beagle")
        run(["cmake", "-S", source, "-B", build, "-DCMAKE_BUILD_TYPE=Release",
             "-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=OFF", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF",
             "-DAIOI_BEAGLE_SOURCE_DIR=" + str(args.beagle)])
        run(["cmake", "--build", build, "--parallel", os.environ.get("SLURM_CPUS_PER_TASK", "2"),
             "--target", "aioi", "aioi_edge_likelihood_exact_tests", "aioi_aa_tests",
             "aioi_sequence_preparation_tests", "aioi_sequence_branch_tests", "aioi_subcritical_certificate_tests"])
        common = ["c++", "-std=c++20", "-O3", "-DNDEBUG", "-I" + str(source / "include"), "-I" + str(args.beagle)]
        link = [str(build / "libaioi_core.a"), "-L" + str(build / "lib"), "-lhmsbeagle", "-ldl",
                "-Wl,-rpath," + str(build / "lib"), "-pthread"]
        for variant in ["baseline", "invariant", "memo", "workspace"]:
            src = base / ("publication-" + variant + "-source")
            obj = base / (variant + ".o")
            run(common + ["-c", src / "src/sequence/likelihood.cpp", "-o", obj])
            run(["c++", build / "CMakeFiles/aioi.dir/src/cli/main.cpp.o", obj, *link, "-o", base / variant])
            run(common + [source / "tests/unit/edge_likelihood_exact_tests.cpp",
                          source / "tests/reference/edge_likelihood_reference.cpp", obj, *link,
                          "-o", base / (variant + "-exact-tests")])
            run([base / (variant + "-exact-tests")])
        run(["ctest", "--test-dir", build, "--output-on-failure", "-j1", "-R",
             "edge_likelihood_exact|aa_correctness|sequence_preparation_correctness|sequence_branch_correctness|subcritical_certificate_correctness"])
        paths = [base / v for v in ["baseline", "invariant", "memo", "workspace"]]
        paths += [p for p in (build / "lib").iterdir() if p.is_file()]
        dump(base / "build-receipt.json", dict(status="pass", host=platform.node(),
             compiler=subprocess.check_output(["c++", "--version"], text=True).splitlines()[0],
             binaries={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))
    else:
        sys.path.insert(0, str(source / "benchmarks/generax"))
        import edge_speed_followup as followup
        fair = followup.fair
        out = base / "canary"
        out.mkdir(exist_ok=False)
        rows, differences = [], []
        for family, model, mode in [("HBG284212_sim", "LG+G4+I", "evaluate"),
                                     ("HBG284388_sim", "WAG", "infer")]:
            records, folders = {}, {}
            for variant in ["baseline", "invariant", "memo", "workspace"]:
                folder = out / (family + "-" + mode + "-" + variant)
                command = followup.command(base / variant, family, model, mode, folder)
                row = dict(family=family, model=model, mode=mode, variant=variant,
                           **fair.execute(command, folder, followup.time.perf_counter() + 600))
                rows.append(row)
                dump(out / "rows.json", rows)
                if row["status"] != "success":
                    differences.append(dict(family=family, mode=mode, variant=variant, kind=row["status"]))
                    continue
                folders[variant] = folder
                records[variant] = followup.scientific(fair.read(folder / "aioi.run.json"))
            for variant in ["invariant", "memo", "workspace"]:
                if records.get(variant) != records.get("baseline"):
                    differences.append(dict(family=family, mode=mode, variant=variant, kind="scientific-record"))
                if variant not in folders or "baseline" not in folders:
                    continue
                for suffix in ["gene_tree.nwk", "search.jsonl"]:
                    files = [folders[v] / ("aioi." + suffix) for v in ["baseline", variant]]
                    if files[0].exists() != files[1].exists() or files[0].exists() and files[0].read_bytes() != files[1].read_bytes():
                        differences.append(dict(family=family, mode=mode, variant=variant, kind=suffix))
        dump(out / "verification.json", dict(status="pass" if not differences else "failed", rows=len(rows), differences=differences))
        if differences:
            raise SystemExit("Canary failed; do not submit the full array")


if __name__ == "__main__":
    main()
