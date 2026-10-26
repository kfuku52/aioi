#!/usr/bin/env python3
"""Preregistered longer follow-up, with immutable original controls."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

EXP=Path(__file__).resolve().parent
ROOT=EXP.parents[2]
BASE=ROOT/'benchmarks/results/csubst-20261026-followup'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'use run_serial.py'

def run(args,log):
    with (BASE/log).open('x') as out:
        subprocess.run(list(map(str,args)),cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,check=True)

run([sys.executable,EXP/'experiment.py','build'],'build.log')
variants=['01_aa_propagation','02_aa_propagation_projection']
run([sys.executable,EXP/'experiment.py','verify','--variants',*variants],'verify.log')
checks=json.loads((BASE/'verification.json').read_text())
eligible=[v for v in variants if all(r['exact'] for r in checks if r['variant']==v)]
(BASE/'numerical-gate.json').write_text(json.dumps({'eligible':eligible,'checks':checks},indent=2)+'\n')
if not eligible:raise SystemExit('All variants fail numerical gate; no timing')
run([sys.executable,EXP/'experiment.py','calibrate'],'calibrate.log')
run([sys.executable,EXP/'experiment.py','measure','--variants',*eligible],'selection.log')
summary=json.loads((BASE/'selection/summary.json').read_text())
def passes(rows):
    return (len(rows)==6 and all(r['median_ratio']<=1.05 for r in rows)
            and any(r['median_ratio']<=.95 and r['bootstrap_median_ci95'][1]<1 for r in rows))
passing=[v for v in eligible if passes([r for r in summary if r['variant']==v])]
decision={'selection_passing':passing,'confirmation_status':'not-required-no-passing-candidate'}
if passing:
    def rank(variant):
        aa=[r['median_ratio'] for r in summary if r['variant']==variant and r['cell'].startswith('LG')]
        return (math.exp(sum(math.log(x) for x in aa)/len(aa)),variant)
    selected=min(passing,key=rank)
    decision.update(selected_variant=selected,confirmation_status='pending',
        selected_source_sha256=hashlib.sha256((BASE/'candidates'/selected/'likelihood.cpp').read_bytes()).hexdigest(),
        selected_binary_sha256=hashlib.sha256((BASE/'tools'/selected).read_bytes()).hexdigest())
    (BASE/'selection-decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    run([sys.executable,EXP/'experiment.py','measure','--stage','confirmation','--variants',selected],
        'confirmation.log')
    confirmation=json.loads((BASE/'confirmation/summary.json').read_text())
    decision['confirmation_status']='pass' if passes(confirmation) else 'reject'
(BASE/'selection-decision.json').write_text(json.dumps(decision,indent=2)+'\n')
print(json.dumps(decision),flush=True)
