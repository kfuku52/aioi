#!/usr/bin/env python3
"""Instrument the entire altered TU and probes; frozen dependencies stay release."""
from pathlib import Path
import json
import os
import subprocess

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT=Path(__file__).resolve().parents[3]
EXP=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/04_transition_storage'
BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build'
SOURCE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
BUILD=OUT/'sanitize'
BUILD.mkdir(exist_ok=False)
commands=[]
def run(label,args):
    args=list(map(str,args))
    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
    p=subprocess.run(args,text=True,capture_output=True,env=env)
    (BUILD/(label+'.stdout')).write_text(p.stdout)
    (BUILD/(label+'.stderr')).write_text(p.stderr)
    commands.append(dict(label=label,command=args,exit_code=p.returncode,ASAN_OPTIONS=env['ASAN_OPTIONS'],UBSAN_OPTIONS=env['UBSAN_OPTIONS']))
    (BUILD/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(label,p.returncode,flush=True)
    p.check_returncode()
flags=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O1','-g','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-Wall','-Wextra','-Wpedantic','-Wconversion','-Wshadow','-fno-omit-frame-pointer','-fsanitize=address,undefined','-I'+str(SOURCE/'include'),'-I'+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
link=['-Wl,-search_paths_first','-Wl,-headerpad_max_install_names','-Wl,-rpath,'+str(BASE/'lib'),BASE/'libaioi_core.a',BASE/'lib/libhmsbeagle.1.dylib']
run('candidate-object',flags+['-c',OUT/'source/likelihood.cpp','-o',BUILD/'likelihood.o'])
run('driver-build',flags+[EXP/'driver.cpp',BUILD/'likelihood.o']+link+['-o',BUILD/'driver'])
run('verify',[BUILD/'driver','verify'])
for test in ['sequence_preparation_tests','sequence_branch_tests','sequence_allocation_tests','aa_tests']:
    run('build-'+test,flags+[SOURCE/('tests/unit/'+test+'.cpp'),BUILD/'likelihood.o']+link+['-o',BUILD/test])
    run(test,[BUILD/test])
