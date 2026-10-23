#!/usr/bin/env python3
"""Audit the common recovery guard independently of the optimization."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/04_transition_storage'
SOURCE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
commands=json.loads((OUT/'build-commands.json').read_text())
template=next(x['command'] for x in commands if x['label']=='build-sequence_allocation_tests')
records=[]
for limit in [160,800]:
    source=OUT/f'source/allocation-{limit}.cpp'
    binary=OUT/f'build/guarded-baseline-allocation-{limit}'
    command=[str(source) if str(SOURCE/'tests/unit/sequence_allocation_tests.cpp')==x else str(OUT/'build/baseline-likelihood.o') if x==str(OUT/'build/likelihood.o') else str(binary) if x==str(OUT/'build/sequence_allocation_tests') else x for x in template]
    for phase,args in [('compile',command),('run',[str(binary)])]:
        p=subprocess.run(args,text=True,capture_output=True)
        name=f'guarded-baseline-allocation-{limit}-{phase}'
        (OUT/'build'/f'{name}.stdout').write_text(p.stdout)
        (OUT/'build'/f'{name}.stderr').write_text(p.stderr)
        records.append(dict(limit=limit,phase=phase,command=args,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
        (OUT/'guarded-allocation-validation.json').write_text(json.dumps(records,indent=2)+'\n')
        print(name,p.returncode,p.stdout.strip(),flush=True)
        p.check_returncode()
inventory=list((OUT/'initial-build').glob('*'))+[OUT/'source/baseline-likelihood.cpp',OUT/'source/likelihood.cpp',OUT/'build/baseline-likelihood.o',OUT/'build/likelihood.o']
(OUT/'allocation-diagnostic-hashes.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inventory if p.is_file()},indent=2)+'\n')
