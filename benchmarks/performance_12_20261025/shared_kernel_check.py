#!/usr/bin/env python3
"""Standalone exact-work/timing gates for the actual jointly validated cores.

Requires run_serial.py. Product builds are supplied explicitly; this helper only
links benchmark drivers and creates a fresh output directory. It never creates
or rewrites a build, delivery, or integration validation receipt.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

from setup import sha

HERE = Path(__file__).resolve().parent
PROPOSALS = ("p02", "p11", "p12")
DIRECTORIES = ("src", "include", "cmake", "tests", "schemas", "reference", "aioi_codex_spec_v0.3.0")
TOP_FILES = ("CMakeLists.txt", "CMakePresets.json", "dependencies.lock.json", "AIOI_SPEC.md", "CODEX_PROMPT.md")


def read(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def file_record(path):
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size)


def production(source):
    files = [source / name for name in TOP_FILES]
    for name in DIRECTORIES:
        files += [p for p in (source / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    return {str(p.relative_to(source)): sha(p) for p in sorted(files)}


def headers(source):
    return {str(p.relative_to(source / "include")): sha(p) for p in sorted((source / "include").rglob("*")) if p.is_file()}


def presence(source):
    likelihood = (source / "src/sequence/likelihood.cpp").read_text()
    optimizer = (source / "src/search/optimize.cpp").read_text()
    return dict(p02="logadd(mixture,log_weights[cat]+std::log(probability)+scales[k])" in likelihood,
                p11="result.reserve(left.size()+right.size()+3)" in likelihood,
                p12="std::vector<double> projected,direction,y,hy;" in optimizer)


def build_record(source, build):
    cache, flags = build / "CMakeCache.txt", build / "CMakeFiles/aioi_core.dir/flags.make"
    text = cache.read_text()
    home = Path(re.search(r"^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$", text, re.MULTILINE).group(1)).resolve()
    if home != source:
        raise RuntimeError("CMake build/source mismatch: " + str(build))
    # Preserve argv[0]: c++ may resolve to clang, which changes automatic C++ linking.
    compiler = Path(re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", text, re.MULTILINE).group(1))
    settings = {key: shlex.split(re.search(r"^" + key + r" = (.*)$", flags.read_text(), re.MULTILINE).group(1))
                for key in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS")}
    files = [cache, flags, build / "libaioi_core.a", compiler]
    files += [p for p in (build / "lib").rglob("*") if p.is_file()]
    if not any(p.name.startswith("libhmsbeagle") for p in files):
        raise RuntimeError("Actual BEAGLE libraries missing: " + str(build))
    return dict(source=str(source), build=str(build), compiler=file_record(compiler), flags=settings,
                production=production(source), headers=headers(source), proposals=presence(source),
                files={str(p): file_record(p) for p in sorted(set(files))})


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline-source", "baseline-build", "candidate-source", "candidate-build", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--screening-build-record", type=Path, required=True,
                        help="Read-only historical build.json required by measure.py; never the measured core provenance")
    parser.add_argument("--baseline-commit", default="0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f",
                        help="Fixed Git revision whose production files must match the supplied baseline source")
    args = parser.parse_args()
    if sys.flags.optimize != 0:
        raise SystemExit("Python -O disables measurement/audit assertions; use optimization level 0")
    if os.environ.get("AIOI_PERF12_LOCK_HELD") != "1":
        raise SystemExit("Run through benchmarks/performance_12_20261025/run_serial.py")
    # Unvalidated loader overrides would defeat the recorded per-build RPATHs.
    overrides = [key for key, value in os.environ.items() if value and (key.startswith("DYLD_") or key in ("LD_LIBRARY_PATH", "LD_PRELOAD", "BEAGLE_RESOURCE_LIST"))]
    if overrides:
        raise SystemExit("Remove unvalidated loader overrides: " + ", ".join(overrides))
    output = args.output.resolve()
    if output.exists():
        raise SystemExit("Preserve existing shared-kernel output: " + str(output))
    history = args.screening_build_record.resolve()
    if read(history).get("status") != "pass":
        raise SystemExit("The unmodified measure.py historical build gate is not satisfied")
    inputs = {name: build_record(getattr(args, name + "_source").resolve(), getattr(args, name + "_build").resolve())
              for name in ("baseline", "candidate")}
    output.mkdir(parents=True, exist_ok=False)
    frozen = output / "source"
    frozen.mkdir()
    logs = output / "logs"
    logs.mkdir()
    originals = {str(HERE / name): sha(HERE / name) for name in
                 ("kernel.cpp", "sequence_kernel.cpp", "measure.py", "audit_measurements.py", "setup.py", "shared_kernel_check.py")}
    for filename in originals:
        shutil.copyfile(filename, frozen / Path(filename).name)
    record = dict(status="incomplete", driver_sha256=sha(Path(__file__)), inputs=inputs,
                  input_inventory_sha256=digest(inputs), harness_sources=originals,
                  historical_build_gate=dict(**file_record(history), purpose="Read-only prerequisite of measure.py; not the source of measured libraries"),
                  runtime_routing="Only measure.OUT / build.json reads the unchanged historical receipt; all new records use the supplied fresh output",
                  comparison_scope="Joint source pair; proposal names identify workload panels, not isolated causal effects",
                  source_build_binding="Caller-supplied actual libraries; source-to-build binding requires the separate joint baseline/final build receipts and is not independently verified here",
                  selected_proposals=list(PROPOSALS), series="shared-final", expected_cells=17,
                  repetitions=7, warmup_pairs=1, commands=[], binaries={}, failures=[],
                  raw_paths=dict(series=str(output / "shared-final"), audit=str(output / "measurement-audit-shared-final.json")))

    def save():
        dump(output / "receipt.json", record)

    def guard():
        if sha(history) != record["historical_build_gate"]["sha256"]:
            raise RuntimeError("Historical read-only gate changed")
        for before in inputs.values():
            source = Path(before["source"])
            if production(source) != before["production"] or headers(source) != before["headers"]:
                raise RuntimeError("Actual production/header source changed: " + str(source))
            for filename, item in before["files"].items():
                if sha(Path(filename)) != item["sha256"]:
                    raise RuntimeError("Actual build/compiler/library changed: " + filename)
        for filename, expected in originals.items():
            if sha(Path(filename)) != expected or sha(frozen / Path(filename).name) != expected:
                raise RuntimeError("Harness/helper source changed: " + filename)
        for binary in record["binaries"].values():
            if sha(Path(binary["path"])) != binary["sha256"]:
                raise RuntimeError("Linked benchmark driver changed")
        for wrapper in record.get("runtime_wrappers", {}).values():
            if sha(Path(wrapper["path"])) != wrapper["sha256"]:
                raise RuntimeError("Runtime measurement wrapper changed")

    def run(name, command):
        guard()
        started = time.monotonic()
        stdout, stderr = logs / (name + ".stdout.log"), logs / (name + ".stderr.log")
        with stdout.open("x") as out, stderr.open("x") as err:
            result = subprocess.run(list(map(str, command)), stdout=out, stderr=err, cwd=output)
        row = dict(name=name, command=list(map(str, command)), exit_code=result.returncode,
                   wall_seconds=time.monotonic() - started, stdout=file_record(stdout), stderr=file_record(stderr))
        record["commands"].append(row)
        save()
        guard()
        if result.returncode:
            record["failures"].append(row)
            raise RuntimeError("Shared check command failed: " + name)
        return stdout

    save()
    try:
        repository = HERE.parents[1]
        resolved = run("baseline-git-revision", ["git", "-C", repository, "rev-parse", args.baseline_commit + "^{commit}"]).read_text().strip()
        if not re.fullmatch(r"[0-9a-f]{40}", resolved):
            raise RuntimeError("Baseline commit did not resolve to a full Git SHA")
        archive = output / "baseline-production.tar"
        run("baseline-git-archive", ["git", "-C", repository, "archive", "--format=tar", "--output", archive, resolved, *DIRECTORIES, *TOP_FILES])
        with tarfile.open(archive) as bundle:
            expected = {member.name: hashlib.sha256(bundle.extractfile(member).read()).hexdigest()
                        for member in bundle.getmembers() if member.isfile()}
        if expected != inputs["baseline"]["production"]:
            raise RuntimeError("Supplied baseline production source differs from the fixed Git archive")
        record["baseline_git_binding"] = dict(status="verified", requested=args.baseline_commit, commit=resolved,
            repository=str(repository), archive=file_record(archive), compared_files=len(expected), production_sha256=digest(expected))
        save()
        if inputs["baseline"]["compiler"]["sha256"] != inputs["candidate"]["compiler"]["sha256"]:
            raise RuntimeError("Actual core builds use different compilers")
        for key in ("CXX_DEFINES", "CXX_FLAGS"):
            if inputs["baseline"]["flags"][key] != inputs["candidate"]["flags"][key]:
                raise RuntimeError("Actual core build flags differ: " + key)
        if not all(inputs["candidate"]["proposals"].values()) or any(inputs["baseline"]["proposals"].values()):
            raise RuntimeError("Expected P02/P11/P12 source changes are not isolated by the supplied source pair")
        compiler = Path(inputs["baseline"]["compiler"]["path"])
        record["compiler_version"] = run("compiler-version", [compiler, "--version"]).read_text()
        flags = inputs["baseline"]["flags"]
        common = flags["CXX_DEFINES"] + flags["CXX_INCLUDES"] + flags["CXX_FLAGS"]
        for name, before in inputs.items():
            directory = output / name
            directory.mkdir(exist_ok=False)
            build, source = Path(before["build"]), Path(before["source"])
            links = ["-L" + str(build / "lib"), "-lhmsbeagle", "-Wl,-rpath," + str(build / "lib"), "-ldl", "-pthread"]
            for kernel in ("kernel", "sequence_kernel"):
                for timing in (False, True):
                    binary = directory / (kernel + ("-timing" if timing else ""))
                    definitions = ["-DAIOI_DISABLE_ALLOCATION_COUNT"] if timing else []
                    # Select the actual core's public headers first; retain the
                    # identical baseline compiler/optimization flags for both.
                    run(name + "-" + binary.name, [compiler, "-I" + str(source / "include"), *common, *definitions,
                        frozen / (kernel + ".cpp"), build / "libaioi_core.a", *links, "-o", binary])
                    record["binaries"][name + "/" + binary.name] = dict(**file_record(binary), allocation_counter=not timing,
                        source=str(source), core_library=file_record(build / "libaioi_core.a"), rpath=str(build / "lib"))
                    save()
                    run(name + "-" + binary.name + "-dependencies", ["/usr/bin/otool", "-L", binary])
                    run(name + "-" + binary.name + "-rpaths", ["/usr/bin/otool", "-l", binary])

        # Import the unchanged saved drivers. Route only their legacy build gate
        # to its genuine historical file; do not write a replacement build.json.
        wrapper = frozen / "run_measure.py"
        wrapper.write_text("import sys\nfrom pathlib import Path\nif sys.flags.optimize: raise RuntimeError('Python optimization disables audit assertions')\nimport measure\n"
            "class Outputs:\n    def __truediv__(self, name):\n        return Path(" + repr(str(history)) + ") if name == 'build.json' else Path(" + repr(str(output)) + ") / name\n"
            "measure.OUT = Outputs()\nsys.argv = " + repr([str(frozen / "measure.py"), "--series", "shared-final", "--proposals", *PROPOSALS,
                "--target-seconds", "1", "--baseline-directory", str(output / "baseline"), "--candidate-directory", str(output / "candidate")]) + "\nmeasure.main()\n")
        audit_wrapper = frozen / "run_audit.py"
        audit_wrapper.write_text("import sys\nfrom pathlib import Path\nif sys.flags.optimize: raise RuntimeError('Python optimization disables audit assertions')\nimport audit_measurements\naudit_measurements.OUT = Path(" + repr(str(output)) + ")\n"
                                 "sys.argv = ['audit_measurements.py', 'shared-final']\naudit_measurements.main()\n")
        record["runtime_wrappers"] = dict(measure=file_record(wrapper), audit=file_record(audit_wrapper))
        save()
        run("measure-shared-final", [sys.executable, wrapper])
        run("audit-shared-final", [sys.executable, audit_wrapper])
        series = output / "shared-final"
        plan, summary = read(series / "plan.json"), read(series / "summary.json")
        audit = read(output / "measurement-audit-shared-final.json")
        expected = dict(complete_cells=17, timed_process_records=272, exact_allocation_probe_pairs=17)
        if len(plan["cells"]) != 17 or len(summary) != 17 or plan["repetitions"] != 7 or plan["warmup_pairs"] != 1:
            raise RuntimeError("Unexpected condition/repetition denominator")
        if audit.get("status") != "pass" or any(audit.get("checks", {}).get(k) != v for k, v in expected.items()):
            raise RuntimeError("Independent audit did not verify all 272 process records and 17 probe pairs")
        gates, workload_inputs, benefits = [], [], {name: [] for name in PROPOSALS}
        for item in summary:
            proposal, ratio = item["cell"]["proposal"], item.get("median_wall_ratio")
            if proposal not in benefits or not item["exact"] or item["failures"] or len(item["pairs"]) != 7:
                raise RuntimeError("Missing, failed, or unequal-output cell: " + item["cell"]["id"])
            before, after = [item["probes"][name]["result"] for name in ("baseline", proposal)]
            allocation_gain = after["allocation_count"] < before["allocation_count"]
            benefit = item["improving_pairs"] >= 6 and (ratio <= .95 or (allocation_gain and ratio < 1))
            gate = dict(cell=item["cell"]["id"], proposal=proposal, wall_ratio=ratio, improving_pairs=item["improving_pairs"],
                        allocations_before=before["allocation_count"], allocations_after=after["allocation_count"],
                        regression_pass=ratio <= 1.03, benefit_pass=benefit, input_arguments=item["cell"]["args"],
                        input_sha256=before.get("input_sha256"), correctness_fingerprint=before["correctness_fingerprint"])
            gates.append(gate)
            definition = dict(kernel=item["cell"]["kernel"], arguments=item["cell"]["args"],
                generator_source_sha256=originals[str(HERE / (item["cell"]["kernel"] + ".cpp"))],
                explicit_input_sha256=before.get("input_sha256"), seed=before.get("seed"))
            workload_inputs.append(dict(cell=gate["cell"], definition=definition, definition_sha256=digest(definition),
                                       correctness_fingerprint=before["correctness_fingerprint"]))
            if benefit:
                benefits[proposal].append(gate["cell"])
        record.update(gates=gates, workload_inputs=workload_inputs, qualifying_cells=benefits, independent_audit=audit,
                      raw_paths=dict(series=str(series), audit=str(output / "measurement-audit-shared-final.json")),
                      raw_inventory={str(p.relative_to(output)): file_record(p) for p in sorted(series.rglob("*")) if p.is_file()})
        save()
        if not all(gate["regression_pass"] for gate in gates) or not all(benefits.values()):
            raise RuntimeError("Registered shared-final performance gates failed; retain all observations")
        guard()
        record["status"] = "pass"
        save()
        print(json.dumps(dict(status="pass", cells=17, qualifying_cells=benefits, receipt=str(output / "receipt.json"))), flush=True)
    except BaseException as error:
        if not record["failures"]:
            record["failures"].append(dict(kind="gate_or_integrity", error=type(error).__name__ + ": " + str(error)))
        if (output / "shared-final").exists():
            record["raw_inventory"] = {str(p.relative_to(output)): file_record(p)
                                       for p in sorted((output / "shared-final").rglob("*")) if p.is_file()}
        record.update(status="failed", error=type(error).__name__ + ": " + str(error))
        save()
        raise


if __name__ == "__main__":
    main()
