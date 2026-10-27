"""Registered fixed-work panels, exact values and all attempted processes."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=ROOT/'benchmarks/results/recurrence-fastpaths-20261027'
sys.path.insert(0,str(ROOT/'benchmarks/generax'));import fair_compare as f

def cell(name,ns,ng,shape,action,count,passes,eta,transfer,rho,targets):
    return dict(id=name,args=list(map(str,[ns,ng,shape,action,count,passes,eta,transfer,rho,67108864,4096])),targets=targets)
CELLS=[
    cell('DL8-roots',8,16,'balanced','roots',16,16,0,0,1,['a','b']),
    cell('DL50-SPR',50,100,'balanced','spr',32,4,0,0,1,['a','b']),
    cell('DL1000-cold',1000,128,'balanced','cold',1,2,0,0,1,['a','b']),
    cell('DL64-comb-NNI',64,128,'comb','nni',32,2,0,0,1,['a','b']),
    cell('DTL8-roots',8,16,'balanced','roots',16,16,0,.04,1,['b']),
    cell('DTL50-SPR',50,100,'balanced','spr',32,4,0,.04,1,['b']),
    cell('DTL128-roots',128,128,'balanced','roots',32,2,0,.04,1,['b']),
    cell('DTL1000-cold',1000,128,'balanced','cold',1,2,0,.04,1,['b']),
    cell('DTLX32-roots',32,64,'balanced','roots',16,4,.37,.04,1,[]),
    cell('DTLX128-NNI',128,128,'balanced','nni',16,2,.37,.04,1,[]),
    cell('DTLX32-eta1',32,64,'balanced','roots',16,4,1,.04,1,[]),
    cell('DTLX32-T0',32,64,'balanced','roots',16,4,.37,0,1,['a']),
    cell('partial-DTL50-roots',50,100,'balanced','roots',32,2,0,.04,.7,['b']),
    cell('complete-context8',8,2,'balanced','context',0,200,0,.04,1,['d']),
    cell('complete-context50',50,2,'balanced','context',0,50,0,.04,1,['d']),
    cell('complete-context1000',1000,2,'balanced','context',0,4,0,.04,1,['d']),
    cell('partial-context50',50,2,'balanced','context',0,50,0,.04,.7,[]),
    cell('complete-T0-context8',8,2,'balanced','context',0,200,0,0,1,['d']),
    cell('DTLX32-warm',32,64,'balanced','warm',64,4,.37,.04,1,[]),
    cell('near-complete-context50',50,2,'balanced','context',0,50,0,.04,.999999999999999,[])]

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    p=argparse.ArgumentParser();p.add_argument('--variant',default='baseline');p.add_argument('--profile',action='store_true');p.add_argument('--directory',type=Path,required=True);p.add_argument('--repeats',type=int,default=7);o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    cells=CELLS if o.profile else f.read(HERE/'workloads_ci.json')['cells']
    binaries={v:BASE/'engines'/v/'driver' for v in (['baseline'] if o.profile else ['baseline',o.variant])}
    protocol=dict(cells=cells,warmups=0 if o.profile else 1,repeats=o.repeats,variant=o.variant,host=f.host(),
        engines={v:f.engine(b) for v,b in binaries.items()},profile=o.profile,timeout_seconds=120,
        sources={v:{name:f.sha(BASE/(v+'-source')/name) for name in f.read(BASE/'initial-source.json')} for v in binaries},
        scripts={str(q):f.sha(q) for q in [Path(__file__),HERE/'driver.cpp',HERE/'workloads_ci.json'] if q.exists()},
        gates=dict(exact_values_and_cache=True,target_geomean_max=.97,per_cell_max=1.05,independent_confirmation=True),
        scope='Synthetic fixed work/context setup, not complete ML inference; shared host with unrelated one-CPU inference')
    f.dump(out/'protocol.json',protocol);rows=[];pairs=[]
    for i,c in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            variants=list(binaries) if (i+rep)%2==0 else list(reversed(binaries))
            for v in variants:rows.append(dict(cell=c['id'],repeat=rep,warmup=not o.profile and rep==0,variant=v,status='not-run',folder=str(out/'runs'/f'{i:02d}-{rep}-{v}')))
    f.dump(out/'attempts.json',rows)
    for i,c in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            chosen=[r for r in rows if r['cell']==c['id'] and r['repeat']==rep]
            for r in chosen:
                folder=Path(r['folder']);command=[str(binaries[r['variant']])]+c['args']+['1' if o.profile else '0'];r.update(status='running',command=command);f.dump(out/'attempts.json',rows)
                try:
                    r['measurement']=f.execute(command,folder,time.perf_counter()+120);r['status']=r['measurement']['status'];r['inventory']=f.inventory(folder)
                    if r['status']=='success':r['result']=f.read(folder/'stdout.log')
                except Exception as e:r.update(status='failed',error=repr(e))
                f.dump(out/'attempts.json',rows)
            if not o.profile:
                by={r['variant']:r for r in chosen};b,candidate=[by[v] for v in binaries]
                exact=all(r['status']=='success' for r in chosen) and all(b['result'][key]==candidate['result'][key] for key in ['values','cache'])
                pair=dict(cell=c['id'],repeat=rep,warmup=rep==0,exact=exact,statuses={v:r['status'] for v,r in by.items()})
                if exact:
                    for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                        a,bv=[by[v]['measurement'][k] for v in binaries];pair[k+'_ratio']=bv/a if a and bv else None
                    pair['inner_ratio']=candidate['result']['seconds']/b['result']['seconds']
                pairs.append(pair);f.dump(out/'pairs.json',pairs);print(pair,flush=True)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
    for c in cells:
        pp=[r for r in pairs if r['cell']==c['id'] and not r['warmup']];entry=dict(pairs=len(pp),exact=sum(r['exact'] for r in pp),targets=c['targets'])
        if pp and all(r['exact'] for r in pp):
            for k in ['wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio','inner_ratio']:
                vv=[r[k] for r in pp if r[k] is not None];entry[k]=statistics.median(vv) if vv else None
        summary['cells'][c['id']]=entry
    if pairs and all(r['exact'] for r in pairs):
        targets=[r for r in summary['cells'].values() if any(v in o.variant for v in r['targets'])]
        summary['target_wall_ratio']=math.exp(statistics.mean(math.log(r['wall_seconds_ratio']) for r in targets))
        summary['gate']=summary['target_wall_ratio']<=.97 and all(r['wall_seconds_ratio']<=1.05 for r in summary['cells'].values())
    f.dump(out/'summary.json',summary)
    assert all(r['status']=='success' for r in rows) and all(r['exact'] for r in pairs),'Failed/unequal/unrun slots retained'
    assert all(f.engine(b)==protocol['engines'][v] for v,b in binaries.items())
    assert all(f.sha(q)==h for q,h in protocol['scripts'].items())
    if o.profile:
        for r in rows:print(r['cell'],r['result']['seconds'],flush=True)

if __name__=='__main__':main()
