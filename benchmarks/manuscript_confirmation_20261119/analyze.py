"""Verify the execution inventory and compute stratified, family-paired estimates."""
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
from statistics import mean, median
import dendropy
from dendropy.calculate.treecompare import symmetric_difference
import numpy as np

from prepare import HERE, OUT, fair
from event_accuracy import native_events, truth_events
from latest_six_refresh import METHODS
from trees import parse, summary

def records(path):
    with gzip.open(path,'rt') as f: yield from map(json.loads,f)

def triple(expected,observed):
    x,y=Counter(expected),Counter(observed)
    return [sum((x&y).values()),sum((y-x).values()),sum((x-y).values())]

def ratio(a,b):
    return a/b if b else None

def pooled(rows,k):
    tp,fp,fn=(int(v) for v in np.array([r[k] for r in rows]).sum(0))
    return dict(tp=tp,fp=fp,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn))

def interval(draws):
    return np.quantile(draws,[.025,.975]).tolist()

def score(r,case):
    taxa,_,splits,root=summary(parse(case['true_tree']))
    leaves,rooted,ss,edge=summary(parse(r['tree']))
    assert leaves==taxa==set(case['mapping'])
    ns=dendropy.TaxonNamespace()
    kwargs=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
    expected=dendropy.Tree.get(data=case['true_tree'],**kwargs)
    inferred=dendropy.Tree.get(data=r['tree'],**kwargs)
    assert symmetric_difference(expected,inferred)==len(splits^ss)
    assert all(r.get(k) is not None for k in ('wall_seconds','cpu_seconds','process_peak_rss_bytes'))
    preds=r['pred']
    if r['method'].startswith('aioi'):
        assert native_events(r['raw']['outputs']['reconciliation_document'])==preds
    metrics=dict(rf=len(splits^ss)/(2*(len(leaves)-3)),root=root==edge,
        wall=r['wall_seconds'],cpu=r['cpu_seconds'],rss=r['process_peak_rss_bytes']/2**20,
        any_T2=bool(preds['T2']),any_X=bool(preds['X']),rooted=tuple(sorted(tuple(sorted(c)) for c in rooted)))
    kinds=('D','T2','Lobs','X') if case['panel']=='main' else ('T2',)
    for k in kinds: metrics[k]=triple(case['truth'][k],preds[k])
    if case['panel']=='msc':
        real=(case['donor'],case['recipient'])
        targets=[tuple(tuple(v) for v in json.loads(p)[2:]) for p in preds['T2']]
        match=((real[0],),(real[1],))
        metrics.update(direction=match in targets,reverse=match[::-1] in targets,
            wrong_pair=any(t!=match for t in targets),discordant=case['discordant'])
    return metrics

def summarise(group,inputs,rows,rng):
    eligible=[fam for fam in group if all(rows[fam,m]['status']=='success' for m in METHODS)]
    by=defaultdict(list)
    for i,fam in enumerate(eligible):
        a=inputs[fam];by[a['generator'],a['regime']].append(i)
    def draws():
        return np.concatenate([rng.choice(v,(10000,len(v))) for _,v in sorted(by.items())],axis=1)
    boot=draws()
    arms={}
    for m in METHODS:
        keep=[rows[f,m] for f in eligible]; arm=arms[m]={}
        arm['status']=dict(Counter(rows[f,m]['status'] for f in group))
        arm.update(rf=mean(r['rf'] for r in keep),root=mean(r['root'] for r in keep),any_X=mean(r['any_X'] for r in keep),
                   any_T2=mean(r['any_T2'] for r in keep),wall=median(r['wall'] for r in keep),cpu=median(r['cpu'] for r in keep),rss=median(r['rss'] for r in keep))
        arm['events']={k:pooled(keep,k) for k in ('D','T2','Lobs','X') if k in keep[0]}
        if 'direction' in keep[0]:
            arm.update({k:mean(r[k] for r in keep) for k in ('direction','reverse','wrong_pair')})
    a=[rows[f,'aioi_DTL'] for f in eligible]; b=[rows[f,'aioi_DTLX'] for f in eligible]
    rf=np.array([v['rf']-u['rf'] for u,v in zip(a,b)])
    paired=dict(rf=float(rf.mean()),rf_ci=interval(rf[boot].mean(1)),wins=int(sum(rf<0)),ties=int(sum(rf==0)),losses=int(sum(rf>0)))
    for metric in ('any_T2','direction','wrong_pair'):
        if metric in a[0]:
            delta=np.array([int(v[metric])-int(u[metric]) for u,v in zip(a,b)])
            paired[metric]=[float(delta.mean()),*interval(delta[boot].mean(1))]
    def f1_draw(frame):
        mat=np.array([r['T2'] for r in frame])
        counts=np.stack([mat[:,j][boot].sum(1) for j in range(3)],axis=1)
        den=2*counts[:,0]+counts[:,1]+counts[:,2]
        return np.divide(2*counts[:,0],den,out=np.full(len(den),np.nan),where=den>0)
    delta=f1_draw(b)-f1_draw(a)
    v=delta[np.isfinite(delta)]
    if len(v): paired['T2_f1_ci']=interval(v);paired['T2_f1_valid_draws']=len(v)
    same=[i for i,(u,w) in enumerate(zip(a,b)) if u['rooted']==w['rooted']]
    conditioned={'n':len(same)}
    if same:
        conditioned.update({m:pooled([rows[eligible[i],m] for i in same],'T2') for m in METHODS})
    return dict(planned=len(group),common=len(eligible),arms=arms,paired=paired,same_rooted=conditioned,
                truth_T2=sum(len(inputs[f]['truth']['T2']) for f in group),truth_T2_families=sum(bool(inputs[f]['truth']['T2']) for f in group))

def main():
    inputs={r['family']:r for r in records(OUT/'inputs.jsonl.gz')}
    for c in inputs.values():
        if c['panel']=='main':
            assert truth_events(c['species'],c['history'],c['history']['blocks'])==c['truth']
    rows={}; protocol=fair.read(OUT/'protocol.json')
    key=fair.digest({'protocol':fair.sha(OUT/'protocol.json'),'runner':fair.sha(HERE/'fit.py'),'order_seed':2026111909})
    files=sorted(OUT.glob('fits-*.jsonl.gz'))
    assert len(files)==40 and fair.sha(OUT/'inputs.jsonl.gz')==protocol['input_sha256']
    for file in files:
        receipt=fair.read(file.with_suffix('.receipt.json'))
        assert receipt==dict(key=key,digest=fair.sha(file),rows=240)
        count=0
        for r in records(file):
            fam,m=r['family'],r['method'];assert (fam,m) not in rows
            value={'status':r['status']}
            if r['status']=='success':value.update(score(r,inputs[fam]))
            rows[fam,m]=value;count+=1
        assert count==240
    assert set(rows)=={(f,m) for f in inputs for m in METHODS}
    groups=defaultdict(list)
    for fam,c in inputs.items():
        panel,g,reg=c['panel'],c['generator'],c['regime']
        group_keys=[panel,f'{panel}/{g}',f'{panel}/{g}/{reg}',f'{panel}/regime/{reg}']
        if panel=='msc' and reg=='vertical' and c['discordant']:group_keys+=['msc/discordant-vertical']
        for label in group_keys:groups[label].append(fam)
    result={k:summarise(sorted(v),inputs,rows,np.random.default_rng(2026111910)) for k,v in sorted(groups.items())}
    fair.dump(OUT/'summary.json',dict(expected=9600,families=1600,status=dict(Counter(v['status'] for v in rows.values())),
        methods=METHODS,by_group=result,bootstrap=10000))
    flat=[]
    for (f,m),v in rows.items():
        c=inputs[f]; flat.append(dict(family=f,method=m,panel=c['panel'],generator=c['generator'],regime=c['regime'],
            **{k:x for k,x in v.items() if k not in ('rooted','D','T2','Lobs','X')},
            **{k+'_'+n:val for k in ('D','T2','Lobs','X') if k in v for n,val in zip(('tp','fp','fn'),v[k])}))
    with gzip.open(OUT/'family-metrics.csv.gz','wt') as fp:
        cols=list(dict.fromkeys(k for r in flat for k in r))
        w=csv.DictWriter(fp,fieldnames=cols);w.writeheader();w.writerows(flat)
    print('Audited',len(rows),'fit keys and both truth registries.')
if __name__=='__main__': main()
