import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
rng = random.Random(160540621)

def tree(tips, age):
    if len(tips)==1:
        return tips[0],0.
    split=rng.randrange(1,len(tips))
    children=[tree(group,age*rng.choice((.25,.5,.75)))
              for group in (tips[:split],tips[split:])]
    return '('+','.join(f'{child}:{age-child_age:.17g}' for child,child_age in children)+')',age

cases=[]
for i in range(120):
    n=2+i%8
    age=2.**rng.randrange(-20,21)
    topology=tree([f's{j}' for j in range(n)],age)[0]+';'
    stem=age*rng.choice((.125,.625,1.25))
    rho=rng.uniform(.1,1)
    sites=rng.randrange(1000,100000)
    cases.append(dict(input=f'{topology} {stem:.17g} {rho:.17g} {sites}',age=age,
                      species=n,stem=stem,rho=rho,sites=sites))

source=''.join(c['input']+'\n' for c in cases).encode()
(work/'inputs.txt').write_bytes(source)
observations=[]
outputs={}
for repeat in range(5):
    order=(('before',before),('after',after))
    for arm,executable in (order if repeat%2==0 else order[::-1]):
        for locale in ('classic','localized'):
            path=work/f'{arm}-{locale}.jsonl'
            with (work/'inputs.txt').open('rb') as inp,path.open('wb') as out:
                start=time.monotonic()
                with subprocess.Popen([executable]+([locale] if locale=='localized' else []),stdin=inp,stdout=out) as proc:
                    _,status,usage=os.wait4(proc.pid,0)
                    proc.returncode=os.waitstatus_to_exitcode(status)
                elapsed=time.monotonic()-start
            assert proc.returncode==0
            rows=path.read_bytes().splitlines()
            assert len(rows)==len(cases) and outputs.setdefault((arm,locale),rows)==rows
            observations.append(dict(arm=arm,locale=locale,repeat=repeat,wall_seconds=elapsed,
                cpu_seconds=usage.ru_utime+usage.ru_stime,peak_rss_bytes=usage.ru_maxrss))

invalid_before=0
for index,case in enumerate(cases):
    baseline=outputs[('before','classic')][index]
    assert baseline==outputs[('after','classic')][index]==outputs[('after','localized')][index]
    try:
        json.loads(outputs[('before','localized')][index])
    except json.JSONDecodeError:
        invalid_before+=1
    record=json.loads(baseline)
    time_info=record['time_metadata']
    assert record['species_count']==case['species'] and record['sites']==case['sites']
    assert record['crown_height']==time_info['original_units_per_internal_unit']==case['age']
    assert record['stem_length']==time_info['stem_original']==case['stem']
    assert time_info['stem_internal']==case['stem']/case['age']
    assert all(row['detection_prob']==case['rho'] for row in record['species_quality'])
    case['output_sha256']=hashlib.sha256(baseline).hexdigest()

report=dict(cases=cases,exact=len(cases),invalid_before=invalid_before,invalid_after=0,
            input_sha256=hashlib.sha256(source).hexdigest(),observations=observations)
(work/'oracle-results.json.gz').write_bytes(gzip.compress(json.dumps(report).encode(),mtime=0))
print({k:v for k,v in report.items() if k not in ('cases','observations')})
