"""Audit the paired simulation and export source data for the manuscript."""
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
from statistics import mean, median
import sys
import numpy as np
import dendropy
from dendropy.calculate.treecompare import symmetric_difference
from run import fair, HERE, LENGTHS, METHODS

OUT=HERE.parents[1]/'docs/validation/manuscript-length-20261119'
KINDS=('D','T2','Lobs','X')
def pool(rows,k):
    tp,fp,fn=map(int,np.sum([r['events'][k] for r in rows],axis=0)) if rows else (0,0,0)
    ratio=lambda a,b: a/b if b else None
    return dict(tp=tp,fp=fp,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn))

def audit():
    with gzip.open(OUT/'inputs.json.gz','rt') as f: inputs=json.load(f)
    tasks={(r['family'],r['length']):r for r in inputs}
    with gzip.open(OUT/'results.jsonl.gz','rt') as f: rr={}
    with gzip.open(OUT/'results.jsonl.gz','rt') as f:
        for line in f:
            r=json.loads(line); key=(r['family'],r['length'],r['method'])
            assert key not in rr
            if r['status']=='success':
                ns=dendropy.TaxonNamespace()
                opts=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
                src=tasks[key[:2]]
                a=dendropy.Tree.get(data=src['true_tree'],**opts)
                b=dendropy.Tree.get(data=r['tree'],**opts)
                assert abs(symmetric_difference(a,b)/(2*(len(ns)-3))-r['nrf'])<1e-10
                for k in KINDS:
                    tp,fp,fn=r['events'][k]
                    assert tp+fn==len(src['truth'][k])
                assert all(r[k] is not None for k in ('wall_seconds','cpu_seconds','process_peak_rss_bytes'))
            r.pop('raw',None)
            rr[key]=r
    expected={(name,n,m) for name,n in tasks for m in METHODS}
    if set(rr)!=expected:raise ValueError(f'Incomplete inventory {len(rr)}/{len(expected)}')
    result={}
    stat={}
    measures=[]
    for n in LENGTHS:
        family=sorted(name for name,length in tasks if length==n and all(rr[name,n,m]['status']=='success' for m in METHODS))
        frames={m:[rr[name,n,m] for name in family] for m in METHODS}
        strata=defaultdict(list)
        for i,name in enumerate(family):
            row=tasks[name,n];strata[row['generator'],row['regime']].append(i)
        rng=np.random.default_rng(20261119)
        draws=np.concatenate([rng.choice(v,(10000,len(v))) for _,v in sorted(strata.items())],axis=1)
        delta={}
        for m,fr in frames.items():
            v=np.array([r['nrf'] for r in fr]);bt=v[draws].mean(1)
            stat[f'{n}/{m}']=dict(n=len(fr),status=dict(Counter(rr[name,n,m]['status'] for name,ln in tasks if ln==n)),
                rf=float(v.mean()),ci=np.quantile(bt,[.025,.975]).tolist(),root=mean(r['root_correct'] for r in fr),
                wall=median(r['wall_seconds'] for r in fr),cpu=median(r['cpu_seconds'] for r in fr),
                rss_mib=median(r['process_peak_rss_bytes']/(2**20) for r in fr),events={k:pool(fr,k) for k in KINDS})
            for r in fr:
                measures.append(dict(family=r['family'],length=n,method=m,nrf=r['nrf'],root=r['root_correct'],wall=r['wall_seconds'],cpu=r['cpu_seconds'],rss_mib=r['process_peak_rss_bytes']/2**20))
        dt,dx=frames['aioi_DTL'],frames['aioi_DTLX']
        d=np.array([y['nrf']-x['nrf'] for x,y in zip(dt,dx)])
        delta.update(n=len(d),mean=float(d.mean()),interval95=np.quantile(d[draws].mean(1),[.025,.975]).tolist())
        for field in ('unrooted','rooted'):
            selected=[i for i,(x,y) in enumerate(zip(dt,dx)) if x[field]==y[field]]
            matches=[family[i] for i in selected]
            delta[field]=dict(n=len(matches),families=matches,models={m:{k:pool([frames[m][i] for i in selected],k) for k in KINDS} for m in METHODS})
        result[str(n)]=delta
    out=dict(planned=len(expected),status=dict(Counter(r['status'] for r in rr.values())),per_method=stat,paired=result,
             raw_sha256=fair.sha(OUT/'results.jsonl.gz'),input_sha256=fair.sha(OUT/'inputs.json.gz'))
    fair.dump(OUT/'summary.json',out)
    with gzip.open(OUT/'family-metrics.csv.gz','wt',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(measures[0]));w.writeheader();w.writerows(measures)
    for n in LENGTHS:
        r=result[str(n)]
        print(n,r['n'],r['mean'],r['interval95'],r['unrooted']['n'],r['rooted']['n'])
    print(out['status'])

if __name__=='__main__':audit()
