#!/usr/bin/env python3
"""Compile the complete production operator, unchanged except the registered patch."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
FROZEN=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py, without nested locking.'
parser=argparse.ArgumentParser();parser.add_argument('--sanitizers',action='store_true');args=parser.parse_args()
subprocess.run(['python3',str(HERE/'prepare.py')],check=True)
build=OUT/('sanitizer-build' if args.sanitizers else 'build');build.mkdir(exist_ok=True)
flags_file=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build/CMakeFiles/aioi_core.dir/flags.make'
flags_text=flags_file.read_text()
compiler=re.search(r'^# compile CXX with (.+)$',flags_text,re.M)[1]
compiler_flags=shlex.split(re.search(r'^CXX_FLAGS = (.*)$',flags_text,re.M)[1])
common=[compiler,*compiler_flags,'-I'+str(FROZEN/'include'),'-I'+str(OUT)]
if args.sanitizers:
    common=[flag for flag in common if flag!='-O3']+['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-g']
commands=[]
def run(command):
    result=subprocess.run(command,text=True,capture_output=True)
    commands.append({'command':command,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
    (build/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if result.returncode: raise SystemExit(result.stderr)
run(common+['-c',str(OUT/'source/src/reconciliation/positive_recipients.cpp'),'-o',str(build/'candidate.o')])
run(common+['-c',str(OUT/'frozen_baseline.cpp'),'-o',str(build/'oracle.o')])
run(common+['-DVERIFY_BASELINE',str(HERE/'driver.cpp'),str(build/'candidate.o'),str(build/'oracle.o'),'-o',str(build/'verify')])
if not args.sanitizers:
    run(common+[str(HERE/'driver.cpp'),str(FROZEN/'src/reconciliation/positive_recipients.cpp'),'-o',str(build/'baseline')])
    run(common+[str(HERE/'driver.cpp'),str(build/'candidate.o'),'-o',str(build/'candidate')])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=[HERE/'driver.cpp',HERE/'prepare.py',HERE/'build.py',HERE/'run.py',FROZEN/'src/reconciliation/positive_recipients.cpp',FROZEN/'include/aioi/detail/positive_recipients.hpp',OUT/'source/src/reconciliation/positive_recipients.cpp']+list(build.glob('*.o'))+[build/'verify']
if not args.sanitizers: paths += [build/'baseline',build/'candidate']
metadata={'flags_make_sha256':sha(flags_file),'compiler_flags':compiler_flags,'compiler':subprocess.run([compiler,'--version'],text=True,capture_output=True,check=True).stdout,'commands':commands,'hashes':{str(p.relative_to(ROOT)):sha(p) for p in paths}}
(build/'manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps({'status':'built','directory':str(build),'sanitizers':args.sanitizers}))
