#!/usr/bin/env python3
"""Consistent full-core/BEAGLE sanitizer audit; invoke through run_serial.py."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
os.environ['ASAN_OPTIONS'] = 'detect_container_overflow=1:halt_on_error=1'
os.environ['UBSAN_OPTIONS'] = 'halt_on_error=1:print_stacktrace=1'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
SNAP = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source'
SOURCE = OUT / 'sanitizer-full-source'
BUILD = OUT / 'sanitizer-full-build'
PATCHED = OUT / 'candidate-source/src/reconciliation/undated.cpp'
LARGE_COLD_DRIVER = OUT / 'source/large-cold-driver.cpp'
CMAKE = ROOT / '.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
assert not SOURCE.exists(), 'preserve prior sanitizer source; inspect before a rerun'
shutil.copytree(SNAP, SOURCE)
shutil.copy2(PATCHED, SOURCE / 'src/reconciliation/undated.cpp')
with (SOURCE / 'CMakeLists.txt').open('a') as handle:
    handle.write('\nadd_executable(aioi_p06_verification "' + str(OWN / 'driver.cpp') + '")\n'
                 'target_link_libraries(aioi_p06_verification PRIVATE aioi_core)\n')
    if LARGE_COLD_DRIVER.exists():
        handle.write('\nadd_executable(aioi_p06_large_cold "' + str(LARGE_COLD_DRIVER) + '")\n'
                     'target_link_libraries(aioi_p06_large_cold PRIVATE aioi_core)\n')
rows = []
def execute(name, cmd, timeout=1800):
    start = time.perf_counter()
    with (OUT / ('sanitizer-full-' + name + '.log')).open('w') as log:
        try:
            p = subprocess.run(list(map(str, cmd)), stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
            row = dict(name=name, command=list(map(str, cmd)), exit_code=p.returncode,
                       status='success' if p.returncode == 0 else 'failed')
        except subprocess.TimeoutExpired:
            row = dict(name=name, command=list(map(str, cmd)), exit_code=None, status='timeout')
    row['wall_seconds'] = time.perf_counter() - start
    rows.append(row)
    manifest = dict(sanitizers='address,undefined; container annotation checks retained',
        environment={name: os.environ[name] for name in ['ASAN_OPTIONS', 'UBSAN_OPTIONS']},
        all_core_and_beagle_instrumented=True, commands=rows,
        source_sha256=hashlib.sha256(PATCHED.read_bytes()).hexdigest(),
        driver_sha256=hashlib.sha256((OWN / 'driver.cpp').read_bytes()).hexdigest())
    if LARGE_COLD_DRIVER.exists():
        manifest['large_cold_driver_sha256'] = hashlib.sha256(LARGE_COLD_DRIVER.read_bytes()).hexdigest()
    for path in [BUILD / 'CMakeFiles/aioi_core.dir/flags.make', BUILD / 'CMakeFiles/aioi_p06_verification.dir/link.txt']:
        if path.exists():
            manifest[str(path.relative_to(OUT))] = dict(text=path.read_text(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (OUT / 'sanitizer-full-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(name, row['status'], flush=True)
    if row['status'] != 'success':
        raise SystemExit(1)

execute('configure', [CMAKE, '-S', SOURCE, '-B', BUILD, '-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_CXX_FLAGS_RELEASE=-O1 -g -DNDEBUG', '-DAIOI_ENABLE_SANITIZERS=ON',
    '-DAIOI_ENABLE_REFERENCE_TESTS=OFF', '-DAIOI_BUILD_BENCHMARKS=OFF', '-DBUILD_TESTING=ON',
    '-DAIOI_BEAGLE_SOURCE_DIR=' + str(ROOT / '.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')])
targets = ['aioi_p06_verification', 'aioi_candidate_dp_tests', 'aioi_directional_root_tests',
    'aioi_reconciliation_reuse_tests', 'aioi_root_stream_tests', 'aioi_model_tests']
if LARGE_COLD_DRIVER.exists():
    targets.append('aioi_p06_large_cold')
execute('build', [CMAKE, '--build', BUILD, '--parallel', '2', '--target', *targets])
execute('verify', [BUILD / 'aioi_p06_verification', 'verify'])
execute('failure', [BUILD / 'aioi_p06_verification', 'failure'])
if LARGE_COLD_DRIVER.exists():
    execute('large-cold', [BUILD / 'aioi_p06_large_cold', 'allocations', 'large_cold'])
execute('ctest', [CMAKE.with_name('ctest'), '--test-dir', BUILD, '--output-on-failure',
    '-R', '^(candidate_dp|directional_root|reconciliation_reuse|root_stream|model)_correctness$'])
