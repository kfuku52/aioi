import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import time

work, before, after = map(Path, sys.argv[1:])
rng = random.Random(298792)

def shape(labels, age):
    if len(labels) == 1:
        return labels[0], 0., ()
    split = rng.randrange(1, len(labels))
    children = tuple(shape(subset, age * rng.choice((.125,.25,.5)))
                     for subset in (labels[:split], labels[split:]))
    return "", age, children

def newick(node):
    label,age,children=node
    if not children:
        return label
    return '('+','.join(newick(c)+f':{age-c[1]:.17g}' for c in children)+')'

def branches(node, stem):
    label,age,children=node
    if not children:
        return {label},[(stem,{label})]
    descendants=set()
    rows=[]
    for child in children:
        leaf_ids,edges=branches(child,age-child[1])
        descendants.update(leaf_ids)
        rows.extend(edges)
    return descendants,rows+[(stem,descendants)]

cases=[]
for index in range(60):
    labels=[f's{n}' for n in range(2+index%7)]
    rng.shuffle(labels)
    crown=2.**rng.randrange(-10,11)
    tree=shape(labels,crown)
    stem=crown*rng.choice((.25,.5,1,2))
    tiny=index<50
    multipliers=[0 if j%5==0 else rng.randint(1,100000)
                 for j in range(len(labels))]
    target=rng.choice([j for j in range(len(labels)) if multipliers[j]])
    if index%4==0:
        multipliers[target]=1
    detection={label:(math.ldexp(k,-1074) if tiny else k*1e-5/3)
               for label,k in zip(labels,multipliers)}
    _,edges=branches(tree,stem)
    volume=math.fsum(length for length,_ in edges)
    norm=max(detection.values())
    for origin in ('uniform','crown'):
        raw=math.log(detection[labels[target]])
        expected_z=None
        if tiny:
            scaled=[(length,math.fsum(detection[l]/norm for l in clade))
                    for length,clade in edges]
            z=(math.fsum(length*mass for length,mass in scaled)/volume
               if origin=='uniform' else scaled[-1][1])
            expected_z=math.log(z)+math.log(norm)
            if origin=='uniform':
                raw+=math.log(math.fsum(length for length,clade in edges
                                       if labels[target] in clade)/volume)
        line=' '.join(map(str,(newick(tree)+';',labels[target]+';',stem,origin,1,0,0,0,
                               *(detection[k] for k in sorted(labels)))))
        cases.append(dict(group='tiny' if tiny else 'control',args=line,
                          raw=raw,log_z=expected_z,origin=origin))
# Ten more independent tiny trees, including the sparsest observation pattern.
for index in range(10):
    labels=[f's{n}' for n in range(3+index%6)]
    tree=shape(labels,1.)
    _,edges=branches(tree,.25)
    volume=math.fsum(length for length,_ in edges)
    for origin in ('uniform','crown'):
        factor=math.fsum(length for length,clade in edges if 's1' in clade)/volume if origin=='uniform' else 1.
        log_z=math.log(math.ldexp(1.,-1074))+math.log(factor)
        line=' '.join((newick(tree)+';','s1;','.25',origin,'1','0','0','0',
                       *('5e-324' if k=='s1' else '0' for k in labels)))
        cases.append(dict(group='tiny',args=line,raw=log_z,log_z=log_z,origin=origin))

input_bytes=''.join(row['args']+'\n' for row in cases).encode()
(work/'oracle-input.txt').write_bytes(input_bytes)
outputs={}
resources=[]
for repeat in range(5):
    arms=(('before',before),('after',after))
    for arm,executable in (arms if repeat%2==0 else arms[::-1]):
        with (work/'oracle-input.txt').open('rb') as inp, (work/f'{arm}.txt').open('wb') as out:
            start=time.monotonic()
            with subprocess.Popen([executable],stdin=inp,stdout=out) as child:
                _,status,usage=os.wait4(child.pid,0)
                child.returncode=os.waitstatus_to_exitcode(status)
            elapsed=time.monotonic()-start
        assert child.returncode==0
        rows=(work/f'{arm}.txt').read_text().splitlines()
        assert len(rows)==len(cases) and outputs.setdefault(arm,rows)==rows
        resources.append(dict(arm=arm,repeat=repeat,wall_seconds=elapsed,
                              cpu_seconds=usage.ru_utime+usage.ru_stime,peak_rss_bytes=usage.ru_maxrss))
summary={}
for i,case in enumerate(cases):
    group=case['group']
    stat=summary.setdefault(group,dict(cases=0,before_mismatches=0,after_mismatches=0))
    stat['cases']+=1
    for arm in outputs:
        line=outputs[arm][i]
        case[arm]=line
        if group=='control':
            assert line==outputs['before'][i]
            continue
        values=line.split()
        correct=False
        if values[0]=='OK':
            _,raw,conditioned=map(float,values[1:])
            correct=(math.isclose(raw,case['raw'],rel_tol=0,abs_tol=2e-12) and
                     math.isclose(conditioned,case['raw']-case['log_z'],rel_tol=0,abs_tol=2e-12))
        stat[f'{arm}_mismatches']+=not correct
        if arm=='after':
            assert correct,case
report=dict(summary=summary,inputs_sha256=hashlib.sha256(input_bytes).hexdigest(),
            cases=cases,resources=resources)
(work/'oracle-results.json.gz').write_bytes(gzip.compress(json.dumps(report).encode(),mtime=0))
print(json.dumps(summary))
