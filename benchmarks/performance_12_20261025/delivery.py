#!/usr/bin/env python3
"""Prepare immutable inputs, validate the selected build, and refresh all five methods.

Use `prepare` before adoption. The `checks` and `five` stages require the study's
run_serial.py execution lock and the final versioned production source.
Existing stage directories are never replaced, including failed attempts.
"""
import argparse
import collections
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time

from setup import ASSETS, BEAGLE, CMAKE, OUT, ROOT, sha

HERE = Path(__file__).resolve().parent
VERSION = re.search(r'AIOI_SOFTWARE_VERSION="([^"]+)"', (ROOT / "CMakeLists.txt").read_text()).group(1)
SUITE_PATH = HERE / "fair_suite.json"
SUITE = {
    "schema": "aioi-five-method-suite-1",
    "description": "Twelve-proposal runtime study: unchanged standing 112-input/20-family cohort, all five methods, fresh final-binary timings, no outcome-based method selection.",
    "sources": [
        {"directory": "benchmarks/results/inside-reuse-heldout", "select": "all", "namespace": "inside"},
        {"directory": "benchmarks/results/generax-ml-heldout", "select": "DL-first-four-families", "namespace": "dl"},
    ],
    "budget_seconds": 60.0,
    "aioi_total_cap": 500000,
    "repetitions": 1,
    "seed": 0,
    "spr_radius": 5,
    "timing_epoch": "performance-12-20261025-final-v1",
}
SOURCE_DIRECTORIES = ("src", "include", "cmake", "tests", "schemas", "reference", "aioi_codex_spec_v0.3.0")
SOURCE_FILES = ("CMakeLists.txt", "CMakePresets.json", "dependencies.lock.json", "AIOI_SPEC.md", "CODEX_PROMPT.md")
ACTIVE_STAGE = None


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def read(path):
    return json.loads(path.read_text())


def file_record(path):
    record = dict(sha256=sha(path), bytes=path.stat().st_size)
    if path.is_symlink():
        record["symlink"] = os.readlink(path)
    return record


def source_inventory():
    paths = [ROOT / name for name in SOURCE_FILES]
    for directory in SOURCE_DIRECTORIES:
        paths.extend(path for path in (ROOT / directory).rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc")
    return {str(path.relative_to(ROOT)): file_record(path) for path in sorted(set(paths))}


def verify_bundle():
    bundle = ROOT / "aioi_codex_spec_v0.3.0"
    manifest = read(bundle / "manifest_sha256.json")["files"]
    actual = {str(path.relative_to(bundle)) for path in bundle.rglob("*")
              if path.is_file() and path.name != "manifest_sha256.json" and "__pycache__" not in path.parts and path.suffix != ".pyc"}
    if actual != set(manifest):
        raise RuntimeError("Original specification bundle file inventory changed")
    for relative, expected in manifest.items():
        if sha(bundle / relative) != expected:
            raise RuntimeError("Original specification bundle changed: " + relative)
    baseline_manifest = OUT / "baseline-source-manifest.json"
    expected = read(baseline_manifest)["aioi_codex_spec_v0.3.0/manifest_sha256.json"]
    if sha(bundle / "manifest_sha256.json") != expected:
        raise RuntimeError("Original specification manifest changed")
    return dict(files=len(manifest), manifest_sha256=expected)


def input_inventory():
    record = read(OUT / "delivery-prepare/copy-record.json")
    for source in record["sources"]:
        target = ROOT / source["destination"]
        actual = {str(path.relative_to(target)): file_record(path) for path in target.rglob("*") if path.is_file()}
        if actual != source["files"]:
            raise RuntimeError("Copied standing inputs changed: " + str(target))
    if read(SUITE_PATH) != SUITE:
        raise RuntimeError("Registered five-method suite changed")
    return dict(copy_record_sha256=sha(OUT / "delivery-prepare/copy-record.json"), suite_sha256=sha(SUITE_PATH))


def prepare():
    directory = OUT / "delivery-prepare"
    if directory.exists():
        raise SystemExit("Preserve existing preparation: " + str(directory))
    destinations = [ROOT / source["directory"] for source in SUITE["sources"]]
    if any(path.exists() for path in destinations):
        raise SystemExit("Standing input destinations must be absent; no existing data is overwritten")
    if SUITE_PATH.exists() and read(SUITE_PATH) != SUITE:
        raise SystemExit("Preserve existing registered suite: " + str(SUITE_PATH))
    directory.mkdir(parents=True, exist_ok=False)
    receipt = dict(status="incomplete", driver_sha256=sha(Path(__file__)), sources=[])
    shutil.copyfile(Path(__file__), directory / "delivery.py")
    dump(directory / "copy-record.json", receipt)
    try:
        for config, target in zip(SUITE["sources"], destinations):
            source = ASSETS / config["directory"]
            wanted = [source / "datasets.json", source / "input-sha256.json"]
            wanted.extend(path for path in (source / "data").rglob("*") if path.is_file())
            if not (source / "data").is_dir() or any(not path.is_file() for path in wanted):
                raise RuntimeError("Missing standing input source: " + str(source))
            if any(path.is_symlink() for path in (source / "data").rglob("*")):
                raise RuntimeError("Standing source contains symlinks; inspect before copying: " + str(source))
            target.mkdir(parents=True, exist_ok=False)
            inventory = {}
            for path in sorted(wanted):
                relative = str(path.relative_to(source))
                expected = file_record(path)
                destination = target / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, destination)
                if file_record(path) != expected or file_record(destination) != expected or destination.is_symlink():
                    raise RuntimeError("Input copy mismatch: " + relative)
                inventory[relative] = expected
            outside_copy_scope = []
            for relative, expected in read(target / "input-sha256.json").items():
                if relative not in inventory and not relative.startswith("data/"):
                    outside_copy_scope.append(relative)
                    continue
                if relative not in inventory or inventory[relative]["sha256"] != expected:
                    raise RuntimeError("Saved input manifest mismatch: " + relative)
            receipt["sources"].append(dict(source=str(source), destination=config["directory"], files=inventory,
                                           copied_files=len(inventory), copied_bytes=sum(item["bytes"] for item in inventory.values()),
                                           manifest_entries_outside_requested_copy_scope=outside_copy_scope))
            dump(directory / "copy-record.json", receipt)
        if not SUITE_PATH.exists():
            dump(SUITE_PATH, SUITE)
        sys.path.insert(0, str(ROOT / "benchmarks/generax"))
        import fair_compare
        data = fair_compare.datasets(SUITE)
        families = {row["family"] for row in data}
        methods = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DTL", "aioi_DTLX")
        if len(data) != 112 or len(families) != 20 or tuple(fair_compare.METHODS) != methods:
            raise RuntimeError("Standing suite denominator or method inventory changed")
        receipt.update(status="pass", datasets=len(data), families=len(families), methods=methods,
                       scheduled_rows=len(data) * len(methods), suite_sha256=sha(SUITE_PATH),
                       dataset_ids=[row["id"] for row in data], bundle=verify_bundle())
        dump(directory / "copy-record.json", receipt)
        input_inventory()
    except BaseException as error:
        receipt.update(status="failed", error=type(error).__name__ + ": " + str(error))
        dump(directory / "copy-record.json", receipt)
        raise
    print(json.dumps(dict(status=receipt["status"], copied_files=sum(row["copied_files"] for row in receipt["sources"]),
                          copied_bytes=sum(row["copied_bytes"] for row in receipt["sources"]), datasets=112, families=20,
                          scheduled_rows=560, receipt=str(directory / "copy-record.json"))), flush=True)


class Stage:
    def __init__(self, name, manifest=None):
        global ACTIVE_STAGE
        if os.environ.get("AIOI_PERF12_LOCK_HELD") != "1":
            raise SystemExit("Run checks/five through the study run_serial.py")
        if sys.version_info < (3, 12):
            raise SystemExit("Use the bundled Python 3.12+ development interpreter")
        self.directory = OUT / name
        self.directory.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(Path(__file__), self.directory / "delivery.py")
        self.manifest = source_inventory() if manifest is None else manifest
        dump(self.directory / "source-manifest.json", self.manifest)
        self.record = dict(status="incomplete", stage=name, driver_sha256=sha(Path(__file__)),
                           expected_version=VERSION, source_manifest_sha256=sha(self.directory / "source-manifest.json"),
                           commands=[])
        ACTIVE_STAGE = self
        self.save()
        self.record.update(inputs=input_inventory(), original_bundle=verify_bundle())
        self.save()
        self.verify()

    def save(self):
        dump(self.directory / "result.json", self.record)

    def verify(self):
        if source_inventory() != self.manifest:
            self.record.update(status="source-changed")
            self.save()
            raise RuntimeError("Production/verification source changed during delivery")
        input_inventory()
        verify_bundle()

    def run(self, name, command, environment, cwd=ROOT):
        self.verify()
        row = dict(name=name, command=list(map(str, command)), cwd=str(cwd),
                   environment={key: environment.get(key) for key in ("PYTHONPATH", "ASAN_OPTIONS", "UBSAN_OPTIONS")})
        row["argument_file_sha256"] = {str(item): sha(Path(item)) for item in row["command"] if Path(item).is_file()}
        print("delivery", name, flush=True)
        started = time.monotonic()
        with (self.directory / (name + ".stdout.log")).open("w") as stdout, (self.directory / (name + ".stderr.log")).open("w") as stderr:
            completed = subprocess.run(row["command"], cwd=cwd, env=environment, stdout=stdout, stderr=stderr)
        row.update(exit_code=completed.returncode, wall_seconds=time.monotonic() - started,
                   stdout_sha256=sha(self.directory / (name + ".stdout.log")), stderr_sha256=sha(self.directory / (name + ".stderr.log")))
        self.record["commands"].append(row)
        self.save()
        self.verify()
        if completed.returncode:
            self.record.update(status="failed", failing_command=name)
            self.save()
            raise SystemExit(completed.returncode)
        print(name, completed.returncode, flush=True)


def development_environment():
    return dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                PYTHONPATH=str(ASSETS / ".bench-deps/dtlx-python") + os.pathsep + str(ASSETS / ".bench-deps/python"))


def checks():
    release, safety, install = OUT / "final-release", OUT / "final-sanitize", OUT / "install"
    if any(path.exists() for path in (OUT / "delivery", release, safety, install)):
        raise SystemExit("Preserve existing final delivery/build/install directories")
    stage = Stage("delivery")
    native_env = {key: value for key, value in os.environ.items() if key not in ("PYTHONPATH", "PYTHONHOME")}
    env = development_environment()
    sanitizer = dict(native_env, ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1",
                     UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    common = ["-DBUILD_TESTING=ON", "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_BEAGLE_SOURCE_DIR=" + str(BEAGLE)]
    stage.run("native-configure", [CMAKE, "-S", ROOT, "-B", release, "-DCMAKE_BUILD_TYPE=Release", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", *common], native_env)
    stage.run("native-build", [CMAKE, "--build", release, "--parallel", "2"], native_env)
    stage.run("native-ctest", [CMAKE.with_name("ctest"), "--test-dir", release, "--output-on-failure", "--parallel", "2"], native_env)
    stage.run("native-install", [CMAKE, "--install", release, "--prefix", install], native_env)
    clean_loader = {key: value for key, value in native_env.items() if not key.startswith("DYLD_") and key not in ("LD_LIBRARY_PATH", "LD_PRELOAD", "BEAGLE_RESOURCE_LIST")}
    stage.run("installed-version", [install / "bin/aioi", "--version"], clean_loader, cwd=stage.directory)
    stage.run("installed-version-contract", [CMAKE, "-DAIOI_EXECUTABLE=" + str(install / "bin/aioi"),
               "-DAIOI_EXPECTED_VERSION=" + VERSION, "-P", ROOT / "tests/integration/version_contract.cmake"], clean_loader, cwd=stage.directory)
    stage.run("reference-configure", [CMAKE, "-S", ROOT, "-B", release, "-DCMAKE_BUILD_TYPE=Release", "-DAIOI_ENABLE_REFERENCE_TESTS=ON",
               "-DPython3_EXECUTABLE=" + sys.executable, *common], env)
    stage.run("reference-build", [CMAKE, "--build", release, "--parallel", "2"], env)
    stage.run("reference-ctest", [CMAKE.with_name("ctest"), "--test-dir", release, "--output-on-failure", "--parallel", "2"], env)
    stage.run("safety-configure", [CMAKE, "-S", ROOT, "-B", safety, "-DCMAKE_BUILD_TYPE=Debug", "-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_ENABLE_SANITIZERS=ON", *common], sanitizer)
    stage.run("safety-build", [CMAKE, "--build", safety, "--parallel", "2"], sanitizer)
    stage.run("safety-ctest", [CMAKE.with_name("ctest"), "--test-dir", safety, "--output-on-failure", "--parallel", "2"], sanitizer)
    stage.verify()
    binaries = [release / "aioi", safety / "aioi", install / "bin/aioi"]
    for base in (release / "lib", safety / "lib", install / "lib"):
        binaries.extend(path for path in base.rglob("*") if path.is_file())
    sanitizer_flags = {}
    for target in ("aioi_core", "aioi_beagle", "aioi_beagle_cpu"):
        path = safety / "CMakeFiles" / (target + ".dir") / "flags.make"
        text = path.read_text()
        if "-DNDEBUG" in text or "-O1" not in text or "-fsanitize=address,undefined" not in text:
            raise RuntimeError("Safety flags do not preserve the registered instrumentation/assertions: " + target)
        sanitizer_flags[target] = dict(**file_record(path), text=text)
    stage.record.update(status="pass", binaries={str(path): file_record(path) for path in sorted(set(binaries))},
                        sanitizer_optimization="Debug -O1 -g, assertions enabled; all native CTests and core/BEAGLE instrumented",
                        sanitizer_flags=sanitizer_flags,
                        sanitizer_environment={key: sanitizer[key] for key in ("ASAN_OPTIONS", "UBSAN_OPTIONS")},
                        installed_removed_variables=sorted(set(os.environ) - set(clean_loader)))
    stage.save()
    print(json.dumps(dict(status="pass", receipt=str(stage.directory / "result.json"))), flush=True)


def five():
    previous = read(OUT / "delivery/result.json")
    if previous.get("status") != "pass":
        raise SystemExit("Final delivery checks must pass before inference")
    if any(path.exists() for path in (OUT / "delivery-five", OUT / "five", OUT / "five-cache")):
        raise SystemExit("Preserve existing five-method stage/results/cache")
    manifest = read(OUT / "delivery/source-manifest.json")
    stage = Stage("delivery-five", manifest)
    env = development_environment()
    binary = OUT / "final-release/aioi"
    expected = previous["binaries"][str(binary)]["sha256"]
    if sha(binary) != expected:
        raise SystemExit("Final executable differs from the checked binary")
    generax = ASSETS / ".bench-deps/GeneRax-2.1.3/build-optimized/bin/generax"
    stage.run("five-methods", [sys.executable, ROOT / "benchmarks/generax/fair_compare.py", "--aioi", binary,
               "--generax", generax, "--suite", SUITE_PATH, "--directory", OUT / "five", "--cache", OUT / "five-cache", "--no-import"], env)
    stage.run("five-independent-audit", [sys.executable, ROOT / "benchmarks/generax/fair_compare_verify.py", "--directory", OUT / "five",
               "--cache", OUT / "five-cache", "--output", stage.directory / "independent-audit.json"], env)
    rows = read(OUT / "five/results.json")
    protocol = read(OUT / "five/protocol.json")
    audit = read(stage.directory / "independent-audit.json")
    methods = set(SUITE.get("methods", ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DTL", "aioi_DTLX")))
    if len(rows) != 560 or len(protocol["datasets"]) != 112 or len({row["family"] for row in protocol["datasets"]}) != 20:
        raise RuntimeError("Incomplete five-method denominator")
    if {row["method"] for row in rows} != methods or len({row.get("key") for row in rows}) != 560 or any(row["reused"] for row in rows):
        raise RuntimeError("Unexpected method/key/reuse inventory")
    if audit.get("rows") != 560 or audit.get("datasets") != 112 or audit.get("checks", {}).get("complete_cache_inventories") != 560:
        raise RuntimeError("Independent audit did not verify all 560 exact keys and inventories")
    stage.verify()
    if sha(binary) != expected:
        raise RuntimeError("Final binary changed during five-method stage")
    stage.record.update(status="pass", datasets=112, families=20, scheduled_rows=560, statuses=dict(collections.Counter(row["status"] for row in rows)),
                        method_statuses={method: dict(collections.Counter(row["status"] for row in rows if row["method"] == method)) for method in sorted(methods)},
                        reused=sum(row["reused"] for row in rows), independent_audit=audit, binary_sha256=expected,
                        outputs={name: file_record(OUT / "five" / name) for name in ("protocol.json", "results.json", "results.csv", "summary.json", "comparison.md")})
    stage.save()
    print(json.dumps(dict(status="pass", statuses=stage.record["statuses"], receipt=str(stage.directory / "result.json"))), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "checks", "five"))
    args = parser.parse_args()
    try:
        {"prepare": prepare, "checks": checks, "five": five}[args.stage]()
    except BaseException as error:
        if ACTIVE_STAGE is not None and ACTIVE_STAGE.record["status"] == "incomplete":
            ACTIVE_STAGE.record.update(status="failed", error=type(error).__name__ + ": " + str(error))
            ACTIVE_STAGE.save()
        raise


if __name__ == "__main__":
    main()
