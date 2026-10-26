#!/usr/bin/env python3
"""Validate and measure the frozen adopted source under one execution lease."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
EXP=Path(__file__).resolve().parent
BASE=ROOT/'benchmarks/results/csubst-20261026'
SOURCE=BASE/'final-source'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
CTEST=CMAKE.with_name('ctest')
PYTHON=Path('/opt/benchmark/python/bin/python3')
RELEASE=ROOT/'build-csubst-20261026'
COMMON=ROOT/'build-csubst-common-baseline-20261026'
SANITIZE=ROOT/'build-csubst-sanitize-20261026'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'use run_serial.py'
PROPOSAL=ROOT/'benchmarks/results/csubst-20261026-followup'
decision=json.loads((PROPOSAL/'selection-decision.json').read_text())
assert decision['confirmation_status']=='pass', 'Only a confirmed candidate can enter integration'
integration=json.loads((BASE/'integration.json').read_text())
assert integration['isolated_selected_source_sha256']==decision['selected_source_sha256']
assert hashlib.sha256((SOURCE/'src/sequence/likelihood.cpp').read_bytes()).hexdigest()==integration['integrated_likelihood_sha256']
env=dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT/'.bench-deps/python'),str(ROOT/'.bench-deps/dtlx-python')]),
         OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')

def run(name,args,extra=None):
    attempt=1
    while True:
        label=f'{name}-attempt{attempt}'
        logfile=BASE/(label+'.log')
        print(label,flush=True)
        with logfile.open('x') as out:
            result=subprocess.run(list(map(str,args)),cwd=ROOT,env=dict(env,**(extra or {})),
                                  stdout=out,stderr=subprocess.STDOUT,check=False)
        receipt=dict(step=name,attempt=attempt,argv=list(map(str,args)),exit_code=result.returncode,
                     stdout_sha256=hashlib.sha256(logfile.read_bytes()).hexdigest())
        (BASE/(label+'.receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n')
        state=dict(receipt,state='passed' if result.returncode==0 else 'waiting-for-root-repair')
        (BASE/'continuation-status.json').write_text(json.dumps(state,indent=2)+'\n')
        if result.returncode==0:return
        print('FAILED: inspect preserved log; waiting at most600s for root retry/abort control',flush=True)
        control=BASE/(label+'.control.json');deadline=time.monotonic()+600
        while not control.exists() and time.monotonic()<deadline:time.sleep(1)
        if not control.exists() or json.loads(control.read_text()).get('action')!='retry':
            raise SystemExit('Stopped after preserved failed command')
        attempt+=1

common=['-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=OFF',
        '-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
run('final-tests-retry',[CTEST,'--test-dir',RELEASE,'--rerun-failed','--output-on-failure'])
run('sanitize-configure',[CMAKE,'-S',SOURCE,'-B',SANITIZE,*common,'-DCMAKE_BUILD_TYPE=Debug',
     '-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF'])
run('sanitize-build',[CMAKE,'--build',SANITIZE,'--parallel','6','--target','aioi_aa_tests',
                     'aioi_sequence_preparation_tests','aioi_sequence_branch_tests','aioi_sequence_transaction_tests'])
run('sanitize-tests',[CTEST,'--test-dir',SANITIZE,'--output-on-failure','-R',
    '^(aa_correctness|sequence_preparation_correctness|sequence_branch_correctness|sequence_transaction_recovery)$'],
    dict(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
run('cli-run',[PYTHON,EXP/'cli_pairs.py','run','--baseline',COMMON/'aioi',
               '--aioi',RELEASE/'aioi'])
run('aa-run',[PYTHON,EXP/'aa_control.py','run','--baseline',COMMON/'aioi',
              '--aioi',RELEASE/'aioi'])
run('standing-run',[PYTHON,EXP/'standing.py','run','--aioi',RELEASE/'aioi'])
run('cli-audit',[PYTHON,EXP/'cli_pairs.py','audit'])
run('aa-audit',[PYTHON,EXP/'aa_control.py','audit'])
run('standing-audit',[PYTHON,EXP/'standing.py','audit'])
run('followup-audit',[PYTHON,EXP/'followup/audit.py','--output',PROPOSAL/'independent-audit-final.json'])
run('initial-audit-final',[PYTHON,EXP/'audit.py','--output',BASE/'independent-audit-final.json'])
print('Build, tests, timing and independent audits complete.',flush=True)
