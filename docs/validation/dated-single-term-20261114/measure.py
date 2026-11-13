import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
rng = random.Random(719668140)

def shape(labels, age, balanced):
    if len(labels) == 1:
        return labels[0], 0., ()
    split = len(labels)//2 if balanced else rng.randrange(1, len(labels))
    return "", age, tuple(shape(group, age*rng.choice((.5,.625,.75,.875)), balanced)
                          for group in (labels[:split], labels[split:]))

def newick(node, lengths):
    label, age, children = node
    if not children:
        return label
    return '(' + ','.join(newick(child,lengths) +
        (f':{age-child[1]:.17g}' if lengths else '') for child in children) + ')'

cells = {}
for n in (24,48,96):
    rows = []
    for index in range(4):
        species_labels = [f's{j:02d}' for j in range(n)]
        gene_labels = [f'g{j:02d}' for j in range(n if index%2==0 else 3*n//2)]
        rng.shuffle(species_labels)
        rng.shuffle(gene_labels)
        species=newick(shape(species_labels,1.,index%2==0),True)+';'
        genes=newick(shape(gene_labels,1.,index%2==1),False)+';'
        rates=[rng.uniform(.07,.15),rng.uniform(.2,.35),rng.uniform(.16,.26)]
        rows.append(' '.join(map(str,(species,genes,'uniform' if index%2==0 else 'crown',
            index//2,.5,0. if index<2 else rng.uniform(.09,.26),.0025,*rates))))
    (work/f'input-{n}.txt').write_text('\n'.join(rows)+'\n')
    for model, pair in [('DTL',rows[:2]),('DTLX',rows[2:])]:
        key=f'{n}-{model}'
        cells[key]='\n'.join(pair)+'\n'
        (work/f'input-{key}.txt').write_text(cells[key])

resources=[]
outputs={}
for n in cells:
    for repeat in range(-1,5):
        arms=[('before',before),('after',after)]
        for arm,exe in (arms if repeat%2==0 else arms[::-1]):
            with (work/f'input-{n}.txt').open('rb') as inp, (work/f'{arm}-{n}.txt').open('wb') as out:
                start=time.monotonic()
                with subprocess.Popen([exe],stdin=inp,stdout=out) as child:
                    _,status,usage=os.wait4(child.pid,0)
                    child.returncode=os.waitstatus_to_exitcode(status)
                wall=time.monotonic()-start
            assert child.returncode==0
            observed=(work/f'{arm}-{n}.txt').read_bytes()
            rows=observed.decode().splitlines()
            assert len(rows)==2 and all(math.isfinite(float(row.split()[2])) for row in rows)
            assert outputs.setdefault(n, observed)==observed, (n,repeat,arm,rows)
            if repeat>=0:
                resources.append(dict(tips=n,arm=arm,repeat=repeat,wall_seconds=wall,
                    cpu_seconds=usage.ru_utime+usage.ru_stime,peak_rss_bytes=usage.ru_maxrss))
summary={}
for n in cells:
    rows=[r for r in resources if r['tips']==n]
    summary[n] = {metric: median(r[metric] for r in rows if r['arm']=='after')/
                          median(r[metric] for r in rows if r['arm']=='before')
                  for metric in ('wall_seconds','cpu_seconds','peak_rss_bytes')}
    summary[n]['input_sha256']=hashlib.sha256(cells[n].encode()).hexdigest()
    summary[n]['output_sha256']=hashlib.sha256(outputs[n]).hexdigest()
report=dict(summary=summary,resources=resources,inputs=cells,
            exact_outputs={n:outputs[n].decode() for n in outputs})
(work/'measurements.json.gz').write_bytes(gzip.compress(json.dumps(report).encode(),mtime=0))
print(json.dumps(summary,indent=2))
