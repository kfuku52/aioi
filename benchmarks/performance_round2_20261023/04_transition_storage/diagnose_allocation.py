#!/usr/bin/env python3
"""Preserve baseline/candidate allocation-recovery diagnostics before timing."""
from pathlib import Path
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
for variant in ['baseline','candidate']:
    for limit in [160,800]:
        source=OUT/f'source/allocation-{limit}.cpp'
        source.write_text((SOURCE/'tests/unit/sequence_allocation_tests.cpp').read_text().replace('failure<160','failure<'+str(limit)))
        binary=OUT/f'build/{variant}-allocation-{limit}'
        # Preserve the failed pre-correction experiment on later reproductions.
        archive=OUT/'initial-build'
        object_path=(archive if archive.exists() else OUT/'build')/('baseline-likelihood.o' if variant=='baseline' else 'likelihood.o')
        command=[str(source) if str(SOURCE/'tests/unit/sequence_allocation_tests.cpp')==x else str(object_path) if x==str(OUT/'build/likelihood.o') else str(binary) if x==str(OUT/'build/sequence_allocation_tests') else x for x in template]
        for phase,args in [('compile',command),('run',[str(binary)])]:
            p=subprocess.run(args,text=True,capture_output=True)
            name=f'{variant}-allocation-{limit}-{phase}'
            (OUT/'build'/f'{name}.stdout').write_text(p.stdout)
            (OUT/'build'/f'{name}.stderr').write_text(p.stderr)
            records.append(dict(variant=variant,limit=limit,phase=phase,command=args,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
            (OUT/'allocation-diagnostic.json').write_text(json.dumps(records,indent=2)+'\n')
            print(name,p.returncode,p.stdout.strip(),flush=True)
            if phase=='compile':p.check_returncode()
