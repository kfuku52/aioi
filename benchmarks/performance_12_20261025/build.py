#!/usr/bin/env python3
"""Build isolated one-TU performance experiments; never edit production sources.

Run once through run_serial.py. Every experiment directory/log/output is fresh;
an existing study receipt or experiments directory is refused, including failures.
The receipt is updated only by this invocation while the shared lock is held.
No timings or verifier executions are performed here.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "benchmarks/performance_12_20261025"
DOCS = ROOT / "docs/performance_12_20261025"
OUT = ROOT / "benchmarks/results/performance-12-20261025"
BASE_SOURCE = OUT / "baseline-source"
BASE_BUILD = OUT / "baseline-build"
EXPERIMENTS = OUT / "experiments"
RECEIPT = OUT / "build.json"
VARIANTS = {
    "p02": "src/sequence/likelihood.cpp",
    "p04": "src/sequence/likelihood.cpp",
    "p05": "src/sequence/likelihood.cpp",
    "p09": "src/search/spr_candidates.cpp",
    "p10": "src/search/root_candidates.cpp",
    "p11": "src/sequence/likelihood.cpp",
    "p12": "src/search/optimize.cpp",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def save_copy(source, destination):
    """Publish a source snapshot, allowing identical existing bytes only."""
    source, destination = Path(source), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = source.read_bytes()
    if destination.exists():
        if destination.read_bytes() != content:
            raise RuntimeError("Refuse source snapshot overwrite: " + str(destination))
    else:
        with destination.open("xb") as stream:
            stream.write(content)
    return dict(path=str(destination), sha256=digest_bytes(content), source=str(source))


def main():
    assert os.environ.get("AIOI_PERF12_LOCK_HELD") == "1", "Use run_serial.py"
    assert not RECEIPT.exists(), "Preserve all previous build attempts"
    assert not EXPERIMENTS.exists(), "Preserve all previous experiment outputs"
    assert json.loads((OUT / "baseline.json").read_text())["status"] == "pass"
    # Refuse to create experiment outputs while a required agent artifact is
    # pending, so a first invocation can simply be delayed without a partial run.
    expected = [Path("/tmp/aioi-perf12-p%02d/report.md" % number) for number in range(1, 13)]
    expected += [Path("/tmp/aioi-perf12-" + name) / "candidate.patch" for name in VARIANTS]
    expected += [Path("/tmp/aioi-perf12-p09/kernel.cpp"), Path("/tmp/aioi-perf12-p02/sequence_kernel.cpp")]
    missing = [str(path) for path in expected if not path.is_file()]
    if missing:
        raise SystemExit("Required agent artifacts pending: " + ", ".join(missing))

    manifest = json.loads((OUT / "baseline-source-manifest.json").read_text())
    assert all(sha(BASE_SOURCE / path) == digest for path, digest in manifest.items()), "Baseline source changed"
    baseline_inputs = [BASE_BUILD / "libaioi_core.a", BASE_BUILD / "aioi",
                       BASE_BUILD / "CMakeFiles/aioi_core.dir/flags.make", OUT / "baseline-source-manifest.json"]
    baseline_inputs += sorted((BASE_BUILD / "lib").glob("*.dylib"))
    baseline_hashes = {str(path): sha(path) for path in baseline_inputs}
    flags_text = (BASE_BUILD / "CMakeFiles/aioi_core.dir/flags.make").read_text()
    settings = {}
    for key in ("CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"):
        settings[key] = shlex.split(re.search(r"^" + key + r" = (.*)$", flags_text, re.MULTILINE).group(1))
    cache_text = (BASE_BUILD / "CMakeCache.txt").read_text()
    compiler = re.search(r"^CMAKE_CXX_COMPILER:FILEPATH=(.*)$", cache_text, re.MULTILINE).group(1)
    compile_flags = settings["CXX_DEFINES"] + settings["CXX_INCLUDES"] + settings["CXX_FLAGS"]
    link_flags = ["-L" + str(BASE_BUILD / "lib"), "-lhmsbeagle", "-Wl,-rpath," + str(BASE_BUILD / "lib"), "-ldl", "-pthread"]
    archive = BASE_BUILD / "libaioi_core.a"
    members = subprocess.check_output(["/usr/bin/ar", "-t", str(archive)], text=True).splitlines()
    object_members = [name for name in members if name.endswith(".o")]
    assert len(object_members) == len(set(object_members)), "Archive member basename collision"
    original_member_hashes = {
        name: digest_bytes(subprocess.check_output(["/usr/bin/ar", "-p", str(archive), name]))
        for name in object_members
    }
    receipt = dict(status="incomplete", started_utc=utc(), writer_pid=os.getpid(),
                   script_sha256=sha(Path(__file__)), host=platform.platform(),
                   baseline_inputs=baseline_hashes, baseline_member_sha256=original_member_hashes,
                   compiler=compiler, compile_flags=compile_flags, link_flags=link_flags,
                   source_snapshots={}, commands=[], variants={})

    def record():
        RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n")

    def run(name, command, cwd=ROOT):
        command = list(map(str, command))
        logfile = EXPERIMENTS / "logs" / (name + ".log")
        print("build", name, flush=True)
        started = time.monotonic()
        with logfile.open("x") as log:
            completed = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        entry = dict(name=name, command=command, cwd=str(cwd), exit_code=completed.returncode,
                     wall_seconds=time.monotonic() - started, log=str(logfile), log_sha256=sha(logfile))
        receipt["commands"].append(entry)
        record()
        if completed.returncode:
            raise RuntimeError("Build command failed: " + name + " (see " + str(logfile) + ")")

    def binary(name, source, library, directory, definitions=(), extras=()):
        destination = directory / name
        assert not destination.exists(), "Refuse binary overwrite"
        command = [compiler, *compile_flags, *definitions, source, *extras, library, *link_flags, "-o", destination]
        run(directory.name + "-" + name, command)
        return dict(path=str(destination), sha256=sha(destination))

    EXPERIMENTS.mkdir()
    (EXPERIMENTS / "logs").mkdir()
    record()
    try:
        # Snapshot all twelve assessments, including rejected patches, without
        # importing any unreviewed production source from the original dirty tree.
        for number in range(1, 13):
            name = "p%02d" % number
            temporary = Path("/tmp/aioi-perf12-" + name)
            for source in sorted(temporary.glob("*.md")) + sorted(temporary.glob("*.patch")):
                key = str(Path(name) / source.name)
                receipt["source_snapshots"]["docs/" + key] = save_copy(source, DOCS / name / source.name)
        for name, filename in [("p08", "rounding_example.cpp"), ("p11", "verification.cpp"),
                               ("p12", "baseline.cpp"), ("p12", "candidate.cpp"), ("p12", "verification_driver.cpp")]:
            source = Path("/tmp/aioi-perf12-" + name) / filename
            if source.exists():
                receipt["source_snapshots"][name + "/" + filename] = save_copy(source, STUDY / name / filename)
        for name, temporary in [("kernel", Path("/tmp/aioi-perf12-p09/kernel.cpp")),
                                ("sequence_kernel", Path("/tmp/aioi-perf12-p02/sequence_kernel.cpp"))]:
            receipt["source_snapshots"][name + ".cpp"] = save_copy(temporary, STUDY / (name + ".cpp"))
        record()

        for name in ["baseline", *VARIANTS]:
            directory = EXPERIMENTS / name
            directory.mkdir()
            library = directory / "libaioi_core.a"
            with library.open("xb") as target:
                target.write(archive.read_bytes())
            variant = dict(path=str(directory), binaries={}, source={}, library={})
            receipt["variants"][name] = variant
            if name != "baseline":
                translation_unit = VARIANTS[name]
                overlay = directory / "source"
                source = overlay / translation_unit
                source.parent.mkdir(parents=True)
                source.write_bytes((BASE_SOURCE / translation_unit).read_bytes())
                patch = DOCS / name / "candidate.patch"
                variant["source"] = dict(path=str(source), baseline_sha256=sha(source), patch_sha256=sha(patch),
                                         translation_unit=translation_unit)
                patch_paths = re.findall(r"^(?:--- a/|\+\+\+ b/)(.+)$", patch.read_text(), re.MULTILINE)
                assert patch_paths and set(patch_paths) == {translation_unit}, "Unexpected patch scope"
                # Outside the enclosing worktree, explicitly prepend the new
                # overlay. Git's subdirectory filtering can otherwise silently
                # skip a root-relative patch from an ignored nested directory.
                patch_command = ["git", "apply", "--unsafe-paths", "--directory=" + str(overlay), patch]
                run(name + "-patch-check", [*patch_command[:2], "--check", *patch_command[2:]], Path("/tmp"))
                run(name + "-patch", patch_command, Path("/tmp"))
                variant["source"]["candidate_sha256"] = sha(source)
                assert variant["source"]["candidate_sha256"] != variant["source"]["baseline_sha256"], "Patch silently skipped"
                member = Path(translation_unit).name + ".o"
                assert member in original_member_hashes
                obj = directory / member
                assert not obj.exists()
                run(name + "-compile", [compiler, *compile_flags, "-c", source, "-o", obj])
                run(name + "-archive", ["/usr/bin/ar", "-r", library, obj])
                run(name + "-ranlib", ["/usr/bin/ranlib", library])
                actual_names = subprocess.check_output(["/usr/bin/ar", "-t", str(library)], text=True).splitlines()
                assert [item for item in actual_names if item.endswith(".o")] == object_members
                actual_hashes = {item: digest_bytes(subprocess.check_output(["/usr/bin/ar", "-p", str(library), item]))
                                 for item in object_members}
                assert all(actual_hashes[item] == digest for item, digest in original_member_hashes.items() if item != member)
                assert actual_hashes[member] == sha(obj)
                variant["object"] = dict(path=str(obj), sha256=sha(obj), replaced_member=member,
                                         unchanged_other_members=len(object_members) - 1)
            variant["library"] = dict(path=str(library), sha256=sha(library))
            for harness in ("kernel", "sequence_kernel"):
                variant["binaries"][harness] = binary(harness, STUDY / (harness + ".cpp"), library, directory)
                timing = harness + "-timing"
                variant["binaries"][timing] = binary(timing, STUDY / (harness + ".cpp"), library, directory,
                                                       definitions=["-DAIOI_DISABLE_ALLOCATION_COUNT"])
            if name == "p11":
                variant["binaries"]["verify"] = binary("verify", STUDY / "p11/verification.cpp", library, directory)
                run(name + "-verification", [directory / "verify"])
                variant["verification"] = json.loads((EXPERIMENTS / "logs" / (name + "-verification.log")).read_text())
                assert variant["verification"]["status"] == "passed"
            if name == "p12":
                variant["binaries"]["verify"] = binary("verify", STUDY / "p12/verification_driver.cpp", library, directory,
                                                       definitions=["-DVERIFY_BASELINE"], extras=[STUDY / "p12/baseline.cpp"])
            record()

        assert all(sha(path) == digest for path, digest in baseline_hashes.items()), "Immutable baseline artifact changed"
        assert all(sha(BASE_SOURCE / path) == digest for path, digest in manifest.items()), "Immutable baseline source changed"
        receipt["status"] = "pass"
        receipt["completed_utc"] = utc()
        receipt["verification_execution"] = "P11 Release verifier run; remaining verifier executions delegated to coordinator"
        record()
        print("isolated builds passed", flush=True)
    except BaseException as error:
        receipt["status"] = "failed"
        receipt["error"] = repr(error)
        receipt["completed_utc"] = utc()
        record()
        raise


if __name__ == "__main__":
    main()
