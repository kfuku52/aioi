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
rng = random.Random(3197621002)

def tree(tips):
    if len(tips) == 1:
        return tips[0]
    split = rng.randrange(1, len(tips))
    return '(' + ','.join(
        tree(group) + ':' + repr(rng.choice((0., .005, 2**-31, 13.25, 1892.75, 3.4e-100)))
        for group in (tips[:split], tips[split:])
    ) + ')'

conditions = []
for index in range(96):
    model = ('DL','DLX','DTL','DTLX')[index % 4]
    species_count = 2 + rng.randrange(4)
    gene_count = species_count + rng.randrange(4)
    labels = [f's{j}' for j in range(species_count)]
    genes = [f'g{j}' for j in range(gene_count)]
    rng.shuffle(labels)
    rng.shuffle(genes)
    params = (rng.uniform(.01,.09), rng.uniform(.025,.08) if 'T' in model else 0.,
              rng.uniform(.2,.5))
    conditions.append(dict(species=tree(labels)+';', genes=tree(genes)+';', model=model,
                           origin='crown' if index % 3 == 0 else 'uniform',
                           conditioned=index % 5 != 0, rho=rng.uniform(.4,.9),
                           rates=params, eta=rng.uniform(.09,.75) if 'X' in model else 0.))
source = ''.join(' '.join(map(str,(c['species'],c['genes'],c['model'],c['origin'],
    int(c['conditioned']),c['rho'],*c['rates'],c['eta'])))+'\n' for c in conditions).encode()
(work/'probe-input.txt').write_bytes(source)
resources = []
outputs = {}
for repeat in range(5):
    arms = [('before',before),('after',after)]
    for arm, exe in (arms if repeat % 2 == 0 else arms[::-1]):
        for loc in ('classic','localized'):
            with (work/'probe-input.txt').open('rb') as inp, (work/f'{arm}-{loc}.jsonl').open('wb') as out, (work/f'{arm}-{loc}.err').open('wb') as err:
                start = time.monotonic()
                with subprocess.Popen([exe,loc],stdin=inp,stdout=out,stderr=err) as child:
                    _, status, usage = os.wait4(child.pid,0)
                    child.returncode = os.waitstatus_to_exitcode(status)
                wall = time.monotonic()-start
            assert child.returncode==0
            assert (work/f'{arm}-{loc}.err').read_text() == '4 Nonfinite document number\n'
            raw = (work/f'{arm}-{loc}.jsonl').read_bytes().splitlines()
            assert len(raw)==len(conditions) and outputs.setdefault((arm,loc),raw)==raw
            resources.append(dict(arm=arm,locale=loc,repeat=repeat,wall_seconds=wall,
                cpu_seconds=usage.ru_utime+usage.ru_stime,peak_rss_bytes=usage.ru_maxrss))

invalid_before=0
events={}
for i,c in enumerate(conditions):
    a=outputs[('before','classic')][i]
    b=outputs[('after','classic')][i]
    localized=outputs[('after','localized')][i]
    assert a==b==localized
    try:
        json.loads(outputs[('before','localized')][i])
    except json.JSONDecodeError:
        invalid_before+=1
    decoded=json.loads(localized)
    r=decoded['reconciliations'][0]
    rates=r['model']['conditions']
    assert [rates[key] for key in ('duplication','transfer','loss')]==list(c['rates'])
    assert rates['eta']==c['eta']
    assert all(rho==c['rho'] for rho in rates['detection'].values())
    for event in r['events']:
        kind=event['type']
        events[kind]=events.get(kind,0)+1
    for transform in decoded['transformations']:
        events['X1']=events.get('X1',0)+len(transform['blocks'])
    c['classic_sha256']=hashlib.sha256(a).hexdigest()
report=dict(cases=len(conditions),classic_exact=len(conditions),
    invalid_localized_before=invalid_before,invalid_localized_after=0,events=events,
    inputs_sha256=hashlib.sha256(source).hexdigest(),conditions=conditions,resources=resources)
(work/'oracle-results.json.gz').write_bytes(gzip.compress(json.dumps(report).encode(),mtime=0))
print({k:v for k,v in report.items() if k not in ('conditions','resources')})
