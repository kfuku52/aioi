#!/usr/bin/env python3
"""Compile standalone optimizer comparators with the whole frozen translation unit."""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch'
FROZEN=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py, no nested locking'
p=argparse.ArgumentParser();p.add_argument('--sanitizers',action='store_true');args=p.parse_args()
subprocess.run(['python3',str(HERE/'prepare.py')],check=True)
BUILD=OUT/('sanitizer-build' if args.sanitizers else 'build');BUILD.mkdir(exist_ok=True)
commands=[]
def run(cmd):
    r=subprocess.run(cmd,text=True,capture_output=True);commands.append(dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
    (BUILD/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode: raise SystemExit(r.stderr)
flags_file=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build/CMakeFiles/aioi_core.dir/flags.make'
settings={}
for line in flags_file.read_text().splitlines():
    if ' = ' in line:
        k,v=line.split(' = ',1);settings[k]=shlex.split(v)
compiler='/Library/Developer/CommandLineTools/usr/bin/c++'
common=[compiler]+settings['CXX_DEFINES']+settings['CXX_INCLUDES']+settings['CXX_FLAGS']
if args.sanitizers: common=[x if x!='-O3' else '-O1' for x in common]
if args.sanitizers: common+=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-g']
run(common+['-c',str(OUT/'candidate-source/src/search/optimize.cpp'),'-o',str(BUILD/'candidate.o')])
run(common+['-c',str(OUT/'frozen_baseline.cpp'),'-o',str(BUILD/'oracle.o')])
run(common+['-DVERIFY_BASELINE',str(HERE/'driver.cpp'),str(BUILD/'candidate.o'),str(BUILD/'oracle.o'),'-o',str(BUILD/'verify')])
if not args.sanitizers:
    run(common+[str(HERE/'driver.cpp'),str(FROZEN/'src/search/optimize.cpp'),'-o',str(BUILD/'baseline')])
    run(common+[str(HERE/'driver.cpp'),str(BUILD/'candidate.o'),'-o',str(BUILD/'candidate')])
    run(common+['-DALLOCATION_PROBE',str(HERE/'driver.cpp'),str(FROZEN/'src/search/optimize.cpp'),'-o',str(BUILD/'baseline-probe')])
    run(common+['-DALLOCATION_PROBE',str(HERE/'driver.cpp'),str(BUILD/'candidate.o'),'-o',str(BUILD/'candidate-probe')])
paths=[HERE/'driver.cpp',HERE/'prepare.py',HERE/'build.py',HERE/'measure.py',FROZEN/'src/search/optimize.cpp',FROZEN/'include/aioi/optimize.hpp',OUT/'candidate-source/src/search/optimize.cpp',OUT/'frozen_baseline.cpp']+list(BUILD.glob('*.o'))+list(BUILD.glob('verify'))
if not args.sanitizers: paths += [BUILD/'baseline',BUILD/'candidate',BUILD/'baseline-probe',BUILD/'candidate-probe']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(BUILD/'manifest.json').write_text(json.dumps(dict(baseline_flags_make=str(flags_file),baseline_flags_make_sha256=sha(flags_file),compiler=subprocess.run([compiler,'--version'],text=True,capture_output=True,check=True).stdout,hashes={str(p.relative_to(ROOT)):sha(p) for p in paths},commands=commands),indent=2)+'\n')
print(json.dumps(dict(status='built',sanitizers=args.sanitizers,directory=str(BUILD))))
