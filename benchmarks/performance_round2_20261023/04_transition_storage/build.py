#!/usr/bin/env python3
"""Build the isolated overlay and verification tools under the study lock."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
EXP = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/04_transition_storage'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-build'
SOURCE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source'
BUILD = OUT / 'build'
BUILD.mkdir(exist_ok=True)
commands = []

def run(label, arguments):
    arguments = list(map(str, arguments))
    process = subprocess.run(arguments, text=True, capture_output=True)
    (BUILD / (label + '.stdout')).write_text(process.stdout)
    (BUILD / (label + '.stderr')).write_text(process.stderr)
    commands.append(dict(label=label, command=arguments, exit_code=process.returncode))
    (OUT / 'build-commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    print(label, process.returncode, flush=True)
    process.check_returncode()

compiler='/Library/Developer/CommandLineTools/usr/bin/c++'
sdk='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk'
flags = [compiler, '-O3', '-DNDEBUG', '-std=c++20', '-arch', 'arm64', '-isysroot', sdk, '-Wall', '-Wextra', '-Wpedantic', '-Wconversion', '-Wshadow', '-I'+str(SOURCE/'include'), '-I'+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
run('candidate-object', flags + ['-c', OUT/'source/likelihood.cpp', '-o', BUILD/'likelihood.o'])
if '--objects-only' in sys.argv:
    raise SystemExit(0)
if not (BASE/'libaioi_core.a').is_file():
    (OUT/'baseline-not-ready.json').write_text(json.dumps({'status':'PENDING','required':str(BASE/'libaioi_core.a')},indent=2)+'\n')
    raise SystemExit(75)
run('baseline-object', flags + ['-c', OUT/'source/baseline-likelihood.cpp', '-o', BUILD/'baseline-likelihood.o'])
link = ['-Wl,-search_paths_first', '-Wl,-headerpad_max_install_names', '-Wl,-rpath,'+str(BASE/'lib'), BASE/'libaioi_core.a', BASE/'lib/libhmsbeagle.1.dylib']
for variant in ['baseline', 'candidate']:
    overlay = [BUILD/('likelihood.o' if variant == 'candidate' else 'baseline-likelihood.o')]
    run(variant+'-driver', flags + [EXP/'driver.cpp'] + overlay + link + ['-o', BUILD/(variant+'-driver')])
    run(variant+'-verify', [BUILD/(variant+'-driver'), 'verify'])
assert (BUILD/'baseline-verify.stdout').read_bytes() == (BUILD/'candidate-verify.stdout').read_bytes(), 'fixed-work verification differs'
for test in ['sequence_preparation_tests','sequence_branch_tests','sequence_allocation_tests','aa_tests']:
    run('build-'+test, flags + [SOURCE/('tests/unit/'+test+'.cpp'), BUILD/'likelihood.o'] + link + ['-o', BUILD/test])
    run(test, [BUILD/test])
inventory = [SOURCE/'src/sequence/likelihood.cpp', OUT/'source/baseline-likelihood.cpp', OUT/'source/likelihood.cpp', EXP/'driver.cpp', EXP/'candidate.patch', EXP/'allocation-recovery.patch', BUILD/'baseline-likelihood.o', BUILD/'likelihood.o', BUILD/'baseline-driver', BUILD/'candidate-driver', BASE/'libaioi_core.a', BASE/'CMakeFiles/aioi_core.dir/flags.make', BASE/'CMakeFiles/aioi.dir/link.txt', BASE/'lib/libhmsbeagle.1.dylib', BASE/'lib/libhmsbeagle-cpu.41.so']
(OUT/'binary-manifest.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inventory},indent=2)+'\n')
(OUT/'baseline-not-ready.json').unlink(missing_ok=True)
