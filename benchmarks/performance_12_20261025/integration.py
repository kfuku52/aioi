#!/usr/bin/env python3
"""Validate and compare the four selected proposals against the publication base.

Stages run through run_serial.py. The original 2814e62 study and measurements
remain historical evidence; all new source/build/measurement outputs are fresh.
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
import tarfile
import time

from setup import ASSETS, BEAGLE, CMAKE, OUT, ROOT, sha

HERE = Path(__file__).resolve().parent
INTEGRATION = OUT / "integration"
BASE_SOURCE = INTEGRATION / "source-baseline"
BASE_BUILD = INTEGRATION / "baseline-build"
FINAL_BUILD = OUT / "final-release"
PUBLICATION_BASE = OUT / "publication-base.json"
PROPOSALS = ("p02", "p10", "p11", "p12")
ACTIVE_RECEIPT = None


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def inventory(directory):
    return {str(path.relative_to(directory)): sha(path) for path in sorted(directory.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}


def artifact(path):
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size)


def build_inputs(build):
    paths = [build / "libaioi_core.a", build / "aioi", build / "CMakeCache.txt",
             build / "CMakeFiles/aioi_core.dir/flags.make"]
    paths += [path for path in (build / "lib").rglob("*") if path.is_file()]
    return {str(path): artifact(path) for path in sorted(set(paths))}


def verify_artifacts(saved):
    for filename, expected in saved.items():
        path = Path(filename)
        if not path.is_file() or sha(path) != expected["sha256"]:
            raise RuntimeError("Immutable build artifact changed: " + filename)


class Receipt:
    def __init__(self, stage):
        global ACTIVE_RECEIPT
        self.path = INTEGRATION / (stage + "-receipt.json")
        if self.path.exists():
            raise RuntimeError("Preserve previous stage receipt: " + str(self.path))
        self.logs = INTEGRATION / "logs" / stage
        self.logs.mkdir(parents=True, exist_ok=False)
        self.record = dict(status="incomplete", stage=stage, started_utc=utc(),
                           driver_sha256=sha(Path(__file__)), commands=[], artifacts={})
        shutil.copyfile(Path(__file__), self.logs / "integration.py")
        self.guard = lambda: None
        self.save()
        ACTIVE_RECEIPT = self

    def save(self):
        dump(self.path, self.record)

    def run(self, name, command, cwd=ROOT):
        self.guard()
        command = list(map(str, command))
        stdout_path = self.logs / (name + ".stdout.log")
        stderr_path = self.logs / (name + ".stderr.log")
        if stdout_path.exists() or stderr_path.exists():
            raise RuntimeError("Preserve previous command output: " + name)
        print("integration", self.record["stage"], name, flush=True)
        started = time.monotonic()
        with stdout_path.open("x") as stdout, stderr_path.open("x") as stderr:
            completed = subprocess.run(command, cwd=cwd, stdout=stdout, stderr=stderr)
        row = dict(name=name, command=command, cwd=str(cwd), exit_code=completed.returncode,
                   wall_seconds=time.monotonic() - started, stdout=artifact(stdout_path), stderr=artifact(stderr_path))
        self.record["commands"].append(row)
        self.save()
        self.guard()
        if completed.returncode:
            raise RuntimeError("Command failed: " + name + " (exit " + str(completed.returncode) + ")")
        return stdout_path

    def fail(self, error):
        self.record.update(status="failed", completed_utc=utc(), error=type(error).__name__ + ": " + str(error))
        self.save()

    def finish(self):
        self.guard()
        self.record.update(status="pass", completed_utc=utc())
        self.save()
        print(json.dumps(dict(status="pass", receipt=str(self.path))), flush=True)


def recorded_base():
    record = read(PUBLICATION_BASE)
    revision = record["sha"]
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise RuntimeError("Publication base must be a fixed full Git SHA")
    return revision, sha(PUBLICATION_BASE)


def baseline():
    revision, publication_hash = recorded_base()
    if INTEGRATION.exists():
        raise SystemExit("Preserve existing integration source/build/results: " + str(INTEGRATION))
    INTEGRATION.mkdir(parents=True, exist_ok=False)
    receipt = Receipt("baseline")
    receipt.record.update(base=revision, publication_base_sha256=publication_hash,
                          cmake=artifact(CMAKE), pinned_beagle=str(BEAGLE))
    receipt.save()
    frozen = None

    def guard():
        if recorded_base() != (revision, publication_hash):
            raise RuntimeError("Recorded publication base changed during baseline validation")
        if frozen is not None and inventory(BASE_SOURCE) != frozen:
            raise RuntimeError("Frozen integration baseline source changed")

    receipt.guard = guard
    try:
        resolved = receipt.run("resolve-base", ["git", "rev-parse", revision + "^{commit}"])
        if resolved.read_text().strip() != revision:
            raise RuntimeError("Publication SHA does not resolve to its recorded commit")
        archive = INTEGRATION / "publication-base.tar"
        receipt.run("archive-base", ["git", "archive", "--format=tar", "--output", archive, revision])
        BASE_SOURCE.mkdir(exist_ok=False)
        with tarfile.open(archive) as bundle:
            bundle.extractall(BASE_SOURCE, filter="data")
        frozen = inventory(BASE_SOURCE)
        dump(INTEGRATION / "baseline-source-manifest.json", frozen)
        receipt.record.update(source_files=len(frozen), source_manifest=artifact(INTEGRATION / "baseline-source-manifest.json"),
                              source_archive=artifact(archive))
        receipt.save()
        common = ["-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF",
                  "-DAIOI_BEAGLE_SOURCE_DIR=" + str(BEAGLE)]
        receipt.run("configure", [CMAKE, "-S", BASE_SOURCE, "-B", BASE_BUILD, "-DCMAKE_BUILD_TYPE=Release", *common])
        receipt.run("build", [CMAKE, "--build", BASE_BUILD, "--parallel", "2"])
        receipt.run("ctest", [CMAKE.with_name("ctest"), "--test-dir", BASE_BUILD, "--output-on-failure", "--parallel", "2"])
        cache = (BASE_BUILD / "CMakeCache.txt").read_text()
        compiler = Path(re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", cache, re.MULTILINE).group(1))
        version_log = receipt.run("compiler-version", [compiler, "--version"])
        receipt.record.update(compiler=artifact(compiler), compiler_version=version_log.read_text(),
                              artifacts=build_inputs(BASE_BUILD), binary_sha256=sha(BASE_BUILD / "aioi"))
        receipt.finish()
    except BaseException as error:
        receipt.fail(error)
        raise


def pairs():
    before = read(INTEGRATION / "baseline-receipt.json")
    if before.get("status") != "pass":
        raise SystemExit("The integration publication baseline must pass first")
    current = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    if current != before["base"]:
        dump(INTEGRATION / "superseded.json", dict(status="superseded", tested_base=before["base"],
             current_main=current, reason="Published main advanced; preserve completed checks and validate a fresh integration"))
        raise SystemExit("Superseded publication base; no old-base measurements started")
    delivery = read(OUT / "delivery/result.json")
    if delivery.get("status") != "pass":
        raise SystemExit("Final delivery checks must pass before integrated pairs")
    fresh = [INTEGRATION / "pairs-receipt.json", INTEGRATION / "pair-source", INTEGRATION / "baseline",
             INTEGRATION / "candidate", OUT / "integrated", OUT / "measurement-audit-integrated.json"]
    if any(path.exists() for path in fresh):
        raise SystemExit("Preserve existing integration pair sources/outputs/measurements")
    frozen = read(INTEGRATION / "baseline-source-manifest.json")
    if inventory(BASE_SOURCE) != frozen:
        raise SystemExit("Integration baseline source differs from its fixed manifest")
    if inventory(ROOT / "include") != inventory(BASE_SOURCE / "include"):
        raise SystemExit("Root and publication-baseline headers differ; identical-harness linking is not established")
    import delivery as delivery_driver
    final_manifest = read(OUT / "delivery/source-manifest.json")
    if delivery_driver.source_inventory() != final_manifest:
        raise SystemExit("Final source differs from the delivery-checked source")
    input_builds = {"baseline": build_inputs(BASE_BUILD), "candidate": build_inputs(FINAL_BUILD)}
    verify_artifacts(before["artifacts"])
    for filename, expected in delivery["binaries"].items():
        if filename == str(FINAL_BUILD / "aioi") or filename.startswith(str(FINAL_BUILD / "lib") + "/"):
            if sha(Path(filename)) != expected["sha256"]:
                raise SystemExit("Final executable/library differs from delivery validation: " + filename)
    settings = {}
    flags_path = BASE_BUILD / "CMakeFiles/aioi_core.dir/flags.make"
    for key in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"):
        settings[key] = shlex.split(re.search(r"^" + key + r" = (.*)$", flags_path.read_text(), re.MULTILINE).group(1))
    cache = (BASE_BUILD / "CMakeCache.txt").read_text()
    compiler = Path(re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", cache, re.MULTILINE).group(1))
    compile_flags = settings["CXX_DEFINES"] + settings["CXX_INCLUDES"] + settings["CXX_FLAGS"]
    receipt = Receipt("pairs")
    receipt.record.update(base=before["base"], compiler=artifact(compiler), compile_flags=compile_flags,
                          baseline_flags=artifact(flags_path), headers_sha256=inventory(BASE_SOURCE / "include"),
                          baseline_receipt=artifact(INTEGRATION / "baseline-receipt.json"), delivery_receipt=artifact(OUT / "delivery/result.json"),
                          source_manifest=artifact(INTEGRATION / "baseline-source-manifest.json"),
                          final_source_manifest=artifact(OUT / "delivery/source-manifest.json"), input_builds=input_builds,
                          harnesses={}, binaries={}, selected_proposals=list(PROPOSALS), expected_cells=23)
    source = INTEGRATION / "pair-source"
    source.mkdir(exist_ok=False)
    originals = {}
    for name in ("kernel.cpp", "sequence_kernel.cpp", "measure.py", "audit_measurements.py", "setup.py", "delivery.py"):
        path = HERE / name
        originals[str(path)] = sha(path)
        shutil.copyfile(path, source / name)
        receipt.record["harnesses"][name] = dict(original=artifact(path), snapshot=artifact(source / name))
    receipt.save()

    def guard():
        if inventory(BASE_SOURCE) != frozen:
            raise RuntimeError("Frozen integration baseline source changed")
        if inventory(ROOT / "include") != inventory(BASE_SOURCE / "include"):
            raise RuntimeError("Production and baseline headers no longer match")
        if delivery_driver.source_inventory() != final_manifest:
            raise RuntimeError("Delivery-checked production source changed")
        if any(sha(Path(path)) != expected for path, expected in originals.items()):
            raise RuntimeError("Harness/measurement driver changed during integration pairs")
        for inputs in input_builds.values():
            verify_artifacts(inputs)
        for binary in receipt.record["binaries"].values():
            if sha(Path(binary["path"])) != binary["sha256"]:
                raise RuntimeError("Integrated harness binary changed")

    receipt.guard = guard
    try:
        version_log = receipt.run("compiler-version", [compiler, "--version"])
        receipt.record["compiler_version"] = version_log.read_text()
        for variant, build in (("baseline", BASE_BUILD), ("candidate", FINAL_BUILD)):
            directory = INTEGRATION / variant
            directory.mkdir(exist_ok=False)
            library = build / "libaioi_core.a"
            link_flags = ["-L" + str(build / "lib"), "-lhmsbeagle", "-Wl,-rpath," + str(build / "lib"), "-ldl", "-pthread"]
            for harness in ("kernel", "sequence_kernel"):
                for timing in (False, True):
                    name = harness + ("-timing" if timing else "")
                    binary = directory / name
                    if binary.exists():
                        raise RuntimeError("Refuse integrated harness overwrite: " + str(binary))
                    definitions = ["-DAIOI_DISABLE_ALLOCATION_COUNT"] if timing else []
                    receipt.run(variant + "-" + name, [compiler, *compile_flags, *definitions,
                                source / (harness + ".cpp"), library, *link_flags, "-o", binary])
                    receipt.record["binaries"][variant + "/" + name] = dict(**artifact(binary), allocation_counter=not timing,
                                                                                       definitions=definitions, core_library=artifact(library),
                                                                                       link_flags=link_flags)
                    receipt.save()
        receipt.run("integrated-measurements", [sys.executable, HERE / "measure.py", "--series", "integrated", "--proposals", *PROPOSALS,
                    "--target-seconds", "1", "--baseline-directory", INTEGRATION / "baseline", "--candidate-directory", INTEGRATION / "candidate"])
        receipt.run("integrated-independent-audit", [sys.executable, HERE / "audit_measurements.py", "integrated"])
        plan = read(OUT / "integrated/plan.json")
        summary = read(OUT / "integrated/summary.json")
        audit = read(OUT / "measurement-audit-integrated.json")
        if len(plan["cells"]) != 23 or len(summary) != 23 or plan["repetitions"] != 7 or plan["warmup_pairs"] != 1:
            raise RuntimeError("Integrated panel does not contain the registered 23 cells and seven pairs")
        if {cell["proposal"] for cell in plan["cells"]} != set(PROPOSALS):
            raise RuntimeError("Integrated proposal inventory changed")
        if any(not row["exact"] or row["failures"] or len(row["pairs"]) != 7 for row in summary):
            raise RuntimeError("Integrated pairs have missing/failing/different-output records")
        expected_checks = dict(complete_cells=23, timed_process_records=368, exact_allocation_probe_pairs=23)
        if audit.get("status") != "pass" or any(audit.get("checks", {}).get(key) != value for key, value in expected_checks.items()):
            raise RuntimeError("Integrated measurement audit denominator differs")
        receipt.record.update(measurement_plan=artifact(OUT / "integrated/plan.json"),
                              measurement_summary=artifact(OUT / "integrated/summary.json"), independent_audit=audit,
                              independent_audit_file=artifact(OUT / "measurement-audit-integrated.json"))
        receipt.finish()
    except BaseException as error:
        receipt.fail(error)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("baseline", "pairs"))
    args = parser.parse_args()
    if os.environ.get("AIOI_PERF12_LOCK_HELD") != "1":
        raise SystemExit("Use the study run_serial.py shared execution lock")
    if sys.version_info < (3, 12):
        raise SystemExit("Use the bundled Python 3.12+ development interpreter")
    try:
        {"baseline": baseline, "pairs": pairs}[args.stage]()
    except BaseException as error:
        if ACTIVE_RECEIPT is not None and ACTIVE_RECEIPT.record["status"] == "incomplete":
            ACTIVE_RECEIPT.fail(error)
        raise


if __name__ == "__main__":
    main()
