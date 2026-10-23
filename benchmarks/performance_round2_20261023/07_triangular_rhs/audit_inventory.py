#!/usr/bin/env python3
"""Final P07 evidence inventory; invoke only through run_serial.py."""
from pathlib import Path
import hashlib
import json
import os

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/07_triangular_rhs'
OWN=Path(__file__).resolve().parent
DOC=ROOT/'docs/performance_round2_20261023/07_triangular_rhs'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda name:json.loads((OUT/name).read_text())
checks=[]
def check(okay,label):
    checks.append(dict(check=label,passed=bool(okay)))
    assert okay,label

prep=read('preparation.json')
check(sha(ROOT/prep['baseline_source'])==prep['baseline_sha256'],'frozen source matches preparation')
check(sha(ROOT/prep['candidate_source'])==prep['candidate_sha256'],'candidate matches preparation')
first=read('first-commands.json')
check(first[-1]['name']=='baseline-verify' and first[-1]['status']=='failed' and 'nesting' in first[-1]['stderr'],'original parser failure retained')
check(not (OUT/'first-raw.json').exists(),'failed attempt has no timing samples')
original=read('first-parser-failure-source/hash.json')
check(sha(OUT/'first-parser-failure-source/driver.cpp')==original['driver_sha256'],'original failed driver source retained')
commands=read('first-corrected-commands.json')
check(len(commands)==149 and all(r['status']=='success' for r in commands),'149 completed commands')
trace=[r['stdout'] for r in commands if r['name'].endswith('-verify')]
check(len(trace)==2 and trace[0]==trace[1],'bit-identical complete traces')
check(json.loads(trace[0].splitlines()[-1])['checks']==1252,'1252 verification checks per variant')
check(all(sha(ROOT/p)==h for p,h in read('first-corrected-hashes.json').items()),'registered source and executable hashes unchanged')
raw=read('first-corrected-raw.json')
check(len(raw)==112 and all(r['status']=='success' for r in raw),'112 successful timing processes')
check(all(r['allocations']==0 for r in raw),'allocation counting disabled during timings')
summary=read('first-corrected-summary.json')
check(len(summary['cells'])==7 and all(r['successful_pairs']==7 and r['equivalent'] for r in summary['cells']),'seven complete exact timing cells')
alloc=read('first-corrected-allocations.json')
check(len(alloc)==7 and all(r['baseline']['hash']==r['candidate']['hash'] for r in alloc),'separate allocation-probe equality')
check(all(r['saved_allocations']==r['baseline']['calls'] for r in alloc if r['cell'].startswith('solve_')),'one allocation saved per direct hot invocation')
archive=read('first-corrected-build/hashes.json')
check(len(archive)==11 and all(sha(OUT/'first-corrected-build'/p)==h and sha(OUT/'build'/p)==h for p,h in archive.items()),'eleven corrected binary/object artifacts archived exactly')
large=next(r for r in summary['cells'] if r['cell']=='solve_large')
check(large['median_paired_kernel_ratio']>1.03,'unchanged regression gate rejects candidate')
files=[p for base in [OWN,DOC,OUT] for p in base.rglob('*') if p.is_file() and p.name!='inventory-audit.json']
result=dict(status='rejected_performance_regression',checks=checks,expected_first_measured_pairs=49,completed_first_measured_pairs=49,original_failed_verification_attempts=1,original_failed_binaries_preserved=False,corrected_binaries_archived=True,extra_validation_omitted_reason='first performance gate failed',sha256={str(p.relative_to(ROOT)):sha(p) for p in files})
(OUT/'inventory-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='sha256'},indent=2))
