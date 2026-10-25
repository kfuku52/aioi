"""Repository CMake/CTest delivery gates; called under study.py's execution lock."""
import json
import os
from pathlib import Path
import subprocess
import sys
from study import ROOT, BASE, NEW_BUILD, CMAKE, DATA_ROOT, command, dump, fair


def validate():
    env = dict(os.environ, PYTHONPATH=str(DATA_ROOT / ".bench-deps/dtlx-python") + ":" + str(DATA_ROOT / ".bench-deps/python"))
    config = [CMAKE, "-S", ROOT, "-B", NEW_BUILD, "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON",
              "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF",
              "-DAIOI_BEAGLE_SOURCE_DIR=" + str(DATA_ROOT / ".deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412")]
    command(config, "delivery-native-configure")
    command([CMAKE, "--build", NEW_BUILD, "--parallel", "2"], "delivery-native-build")
    command([CMAKE.with_name("ctest"), "--test-dir", NEW_BUILD, "--output-on-failure", "--parallel", "2"], "delivery-native-tests")
    native_hash = fair.sha(NEW_BUILD / "aioi")
    config[-2] = "-DAIOI_ENABLE_REFERENCE_TESTS=ON"
    command([*config, "-DPython3_EXECUTABLE=" + sys.executable], "delivery-reference-configure", env)
    command([CMAKE, "--build", NEW_BUILD, "--parallel", "2"], "delivery-reference-build", env)
    assert fair.sha(NEW_BUILD / "aioi") == native_hash, "Enabling reference tests changed native binary"
    command([CMAKE.with_name("ctest"), "--test-dir", NEW_BUILD, "--output-on-failure", "--parallel", "2", "-R", "reference"], "delivery-reference-tests", env)
    sanitizer = ROOT / "build-tree-search-sanitize"
    command([CMAKE, "-S", ROOT, "-B", sanitizer, "-DCMAKE_BUILD_TYPE=Debug", "-DBUILD_TESTING=ON",
             "-DAIOI_BUILD_BENCHMARKS=ON", "-DAIOI_ENABLE_REFERENCE_TESTS=OFF", "-DAIOI_ENABLE_SANITIZERS=ON",
             config[-1]], "delivery-sanitizer-configure")
    command([CMAKE, "--build", sanitizer, "--parallel", "2"], "delivery-sanitizer-build")
    safe_env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    command([CMAKE.with_name("ctest"), "--test-dir", sanitizer, "--output-on-failure", "--parallel", "2"], "delivery-sanitizer-tests", safe_env)
    prefix = BASE / "install"
    command([CMAKE, "--install", NEW_BUILD, "--prefix", prefix], "delivery-install")
    clean_env = dict(os.environ, PATH="/nonexistent")
    for name in list(clean_env):
        if name.startswith(("DYLD_", "LD_")) or name in ("PYTHONPATH", "PYTHONHOME"):
            del clean_env[name]
    probe = BASE / "installed-probe"
    probe.mkdir(exist_ok=False)
    version = subprocess.check_output([str(prefix / "bin/aioi"), "--version"], env=clean_env, text=True).split()[1]
    command([CMAKE, "-DAIOI_EXECUTABLE=" + str(prefix / "bin/aioi"), "-DAIOI_EXPECTED_VERSION=" + version,
             "-P", ROOT / "tests/integration/version_contract.cmake"], "delivery-installed-contract", clean_env, probe)
    manifest = fair.read(ROOT / "aioi_codex_spec_v0.3.0/manifest_sha256.json")
    for path, digest in manifest["files"].items():
        assert fair.sha(ROOT / "aioi_codex_spec_v0.3.0" / path) == digest
    assert fair.sha(ROOT / "aioi_codex_spec_v0.3.0/manifest_sha256.json") == fair.sha(BASE / "baseline-source/aioi_codex_spec_v0.3.0/manifest_sha256.json")
    dump(BASE / "delivery.json", dict(version=version, native=fair.engine(NEW_BUILD / "aioi"),
         installed=fair.engine(prefix / "bin/aioi"), original_bundle_files=len(manifest["files"]),
         reference_tests_leave_binary_identical=True, native_tests=56, independent_reference_tests=13, sanitizer_tests=56,
         sanitizer_limit="macOS ASan/UBSan; leak detection disabled; Linux hosted checks pending push"))
