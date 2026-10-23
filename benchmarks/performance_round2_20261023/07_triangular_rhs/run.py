#!/usr/bin/env python3
"""P07 serialized audits and paired timings; run through run_serial.py."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import statistics
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
parser = argparse.ArgumentParser()
parser.add_argument('--series', default='first')
parser.add_argument('--verify-only', action='store_true')
parser.add_argument('--skip-build', action='store_true')
parser.add_argument('--sanitizer', action='store_true')
args = parser.parse_args()
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/07_triangular_rhs'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-build'
SNAP = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source'
assert (BASE / 'libaioi_core.a').exists(), 'baseline build is not ready'
PATCHED = OUT / 'candidate-source/src/reconciliation/undated.cpp'
assert PATCHED.exists(), 'run prepare.py first'
FLAGS_FILE = BASE / 'CMakeFiles/aioi_core.dir/flags.make'
LINK_FILE = BASE / 'CMakeFiles/aioi.dir/link.txt'
flags_text = FLAGS_FILE.read_text()
COMPILER = re.search(r'^# compile CXX with (.+)$',flags_text,re.M).group(1)
def make_tokens(name):
    return shlex.split(re.search(r'^'+name+r' = (.*)$',flags_text,re.M).group(1))
COMPILE_FLAGS = make_tokens('CXX_DEFINES')+make_tokens('CXX_INCLUDES')+make_tokens('CXX_FLAGS')
link_tokens = shlex.split(LINK_FILE.read_text())
assert link_tokens[0] == COMPILER
LINK_FLAGS = [x for x in link_tokens if x.startswith('-Wl,')]
LINK_LIBS = [str(BASE/'libaioi_core.a'),str(BASE/'lib/libhmsbeagle.1.dylib')]
(OUT/(args.series+'-toolchain.json')).write_text(json.dumps(dict(compiler=COMPILER,compiler_flags=COMPILE_FLAGS,link_flags=LINK_FLAGS,link_libraries=LINK_LIBS,flags_make=flags_text,link_txt=LINK_FILE.read_text(),flags_make_sha256=hashlib.sha256(FLAGS_FILE.read_bytes()).hexdigest(),link_txt_sha256=hashlib.sha256(LINK_FILE.read_bytes()).hexdigest()),indent=2)+'\n')
CELLS = ['solve_tiny', 'solve_medium', 'solve_large', 'evaluate_tiny', 'evaluate_medium', 'evaluate_large', 'evaluate_comb']
TESTS = ['candidate_dp_tests', 'directional_root_tests', 'reconciliation_reuse_tests', 'reconciliation_gradient_tests']
DRIVERS = {mode:OUT / 'build' / (mode+'-driver') for mode in ['baseline', 'candidate']}
SOURCES = {'baseline':SNAP/'src/reconciliation/undated.cpp','candidate':PATCHED}
records = []

def record(name, cmd, timeout=1200):
    start = time.perf_counter()
    row = dict(name=name, command=list(map(str,cmd)), started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    try:
        p = subprocess.run(row['command'],capture_output=True,text=True,timeout=timeout)
        row.update(status='success' if p.returncode == 0 else 'failed',exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    except subprocess.TimeoutExpired as e:
        row.update(status='timeout',exit_code=None,stdout=str(e.stdout or ''),stderr=str(e.stderr or ''))
    row['process_wall_seconds'] = time.perf_counter()-start
    records.append(row)
    (OUT/(args.series+'-commands.json')).write_text(json.dumps(records,indent=2)+'\n')
    return row

def require(row):
    if row['status'] != 'success':
        print(json.dumps(row),flush=True)
        raise SystemExit('failed: '+row['name'])

def build(mode, source, output, driver=False):
    cmd = [COMPILER,*COMPILE_FLAGS]
    if driver:
        cmd += ['-DP07_SOURCE="'+str(SOURCES[mode])+'"',str(source)]
    else:
        cmd.append(str(source))
        if mode == 'candidate':
            cmd.append(str(OUT/'build/candidate-undated.o'))
    cmd += [*LINK_FLAGS,*LINK_LIBS,'-o',str(output)]
    require(record('build-'+output.name,cmd))

if args.sanitizer:
    raise SystemExit('Mixed archive instrumentation is invalid on this libc++; use a consistent full core+BEAGLE sanitizer build or root final affected validation.')

if not args.skip_build:
    require(record('build-candidate-undated-object',[COMPILER,*COMPILE_FLAGS,'-c',PATCHED,'-o',OUT/'build/candidate-undated.o']))
    for mode, driver in DRIVERS.items():
        build(mode,OWN/'driver.cpp',driver,driver=True)
        for test in TESTS:
            build(mode,SNAP/'tests/unit'/(test+'.cpp'),OUT/'build'/(mode+'-'+test))

verification = {}
for mode,driver in DRIVERS.items():
    verification[mode]=record(mode+'-verify',[driver,'verify'])
    require(verification[mode])
    require(record(mode+'-failure-audit',[driver,'failure']))
    for test in TESTS:
        require(record(mode+'-'+test,[OUT/'build'/(mode+'-'+test)]))
if verification['baseline']['stdout'] != verification['candidate']['stdout']:
    raise SystemExit('baseline/candidate exact trace mismatch')
(OUT/(args.series+'-verification.json')).write_text(json.dumps(dict(exact_trace_equal=True,baseline_sha256=hashlib.sha256(verification['baseline']['stdout'].encode()).hexdigest(),candidate_sha256=hashlib.sha256(verification['candidate']['stdout'].encode()).hexdigest()),indent=2)+'\n')

allocations = []
for cell in CELLS:
    pair = {}
    for mode,driver in DRIVERS.items():
        row=record(mode+'-allocations-'+cell,[driver,'allocations',cell],600)
        require(row)
        pair[mode]=json.loads(row['stdout'])
    assert pair['baseline']['hash']==pair['candidate']['hash'],'allocation output hash mismatch'
    assert pair['baseline']['triangular']==pair['candidate']['triangular'],'solve work mismatch'
    allocations.append(dict(cell=cell,baseline=pair['baseline'],candidate=pair['candidate'],saved_allocations=pair['baseline']['allocations']-pair['candidate']['allocations']))
(OUT/(args.series+'-allocations.json')).write_text(json.dumps(allocations,indent=2)+'\n')
files=[OWN/name for name in ['prepare.py','production.patch','driver.cpp','run.py']]
files += [ROOT/'docs/performance_round2_20261023/07_triangular_rhs/registration.md',*SOURCES.values(),BASE/'libaioi_core.a',*DRIVERS.values()]
files += [ROOT/'docs/performance_round2_20261023/07_triangular_rhs/premeasurement-amendment.md',OUT/'build/candidate-undated.o',FLAGS_FILE,LINK_FILE]
(OUT/(args.series+'-hashes.json')).write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n')
print('Exact baseline/candidate trace, allocation recovery and existing unit tests passed.',flush=True)
if args.verify_only:
    raise SystemExit(0)

raw=[]
summary=[]
for cell in CELLS:
    rows=[]
    for rep in range(-1,7):
        for mode in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
            row=record(f'{cell}-{rep}-{mode}',[DRIVERS[mode],'time',cell],600)
            row.update(cell=cell,rep=rep,warmup=rep==-1,mode=mode)
            if row['status']=='success':
                row.update(json.loads(row['stdout']))
            raw.append(row);rows.append(row)
            (OUT/(args.series+'-raw.json')).write_text(json.dumps(raw,indent=2)+'\n')
    ratios=[];equivalent=True
    for rep in range(7):
        pair={r['mode']:r for r in rows if r['rep']==rep}
        if all(r['status']=='success' for r in pair.values()):
            equivalent &= pair['baseline']['hash']==pair['candidate']['hash'] and pair['baseline']['triangular']==pair['candidate']['triangular']
            ratios.append(pair['candidate']['kernel_seconds']/pair['baseline']['kernel_seconds'])
    result=dict(cell=cell,expected_measured_pairs=7,successful_pairs=len(ratios),equivalent=equivalent,paired_kernel_ratios=ratios,median_paired_kernel_ratio=statistics.median(ratios) if ratios else None)
    for mode in DRIVERS:
        samples=[r for r in rows if r['rep']>=0 and r['mode']==mode and r['status']=='success']
        result[mode]={key:statistics.median(r[key] for r in samples) if samples else None for key in ['kernel_seconds','setup_seconds','kernel_cpu_seconds','setup_cpu_seconds','cpu_seconds','peak_rss_bytes','process_wall_seconds','working_memory_bytes']}
    summary.append(result)
    (OUT/(args.series+'-results.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(result),flush=True)
(OUT/(args.series+'-summary.json')).write_text(json.dumps(dict(series=args.series,expected_measured_cells=7,expected_measured_pairs=49,expected_timing_processes=112,failed_or_timed_out_processes=sum(r['status']!='success' for r in raw),cells=summary),indent=2)+'\n')
