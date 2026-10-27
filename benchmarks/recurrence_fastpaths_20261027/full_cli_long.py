"""Paired complete DL/DTL/DTLX inference with exact scientific signatures."""
import argparse
from collections import Counter
import math
import os
from pathlib import Path
import statistics
import time

from run import ROOT,HERE,BASE,f

RESOURCE_KEYS={'DTL_rate_cache_peak_accounted_bytes','accounted_bytes','peak_accounted_bytes'}
def strip(value):
    if isinstance(value,dict):return {k:strip(v) for k,v in value.items() if k not in RESOURCE_KEYS}
    if isinstance(value,list):return [strip(x) for x in value]
    return value
def signature(folder):
    files={p.name:p for p in folder.glob('aioi.*') if p.is_file()}
    assert {'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl'}.issubset(files)
    result={}
    for name,p in files.items():
        if name in ['aioi.run.json','aioi.diagnostics.json']:
            doc=f.read(p);assert doc['status']=='success' and doc['exit_code']==0
            assert abs(doc['final_reconciliation_log_difference'])<=1e-7
            doc.pop('arguments',None);doc['runtime'].pop('seconds',None);doc['runtime'].pop('peak_rss_bytes',None)
            result[name]=f.digest(strip(doc))
        else:result[name]=f.sha(p)
    return result

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    p=argparse.ArgumentParser();p.add_argument('--variant',required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--candidate',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--suite',type=Path,default=HERE/'cli_suite.json');p.add_argument('--repeats',type=int);o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False);suite=f.read(o.suite)
    assert not o.repeats,'Repetition counts are frozen in the amendment'
    amendment=f.read(BASE/'long-series-amendment.json')
    def count(c):return amendment['pair_counts'][c['dataset']+'|'+c['method']]
    inputs={d['id']:d for d in suite['inputs']}
    for d in inputs.values():
        for k,h in d['sha256'].items():assert f.sha(d['paths'][k])==h
    binaries={'baseline':o.baseline.resolve() if o.baseline else BASE/'engines/baseline/aioi',o.variant:o.candidate.resolve() if o.candidate else BASE/'engines'/o.variant/'aioi'}
    engines={v:f.engine(b) for v,b in binaries.items()}
    protocol=dict(suite=suite,repetition_amendment=amendment,engines=engines,host=f.host(),
        scripts={str(q):f.sha(q) for q in [Path(__file__),o.suite,BASE/'long-series-amendment.json']})
    f.dump(out/'protocol.json',protocol);rows=[];pairs=[]
    cells=[dict(dataset=d,method=m) for d in inputs for m in suite['methods']]
    for i,c in enumerate(cells):
        for rep in range(count(c)+1):
            for v in (list(binaries) if (i+rep)%2==0 else list(reversed(binaries))):
                rows.append(dict(**c,repeat=rep,warmup=rep==0,variant=v,status='not-run',folder=str(out/'runs'/f'{i:02d}-{rep}-{v}')))
    f.dump(out/'attempts.json',rows)
    for c in cells:
        reference=None
        for rep in range(count(c)+1):
            chosen=[r for r in rows if r['dataset']==c['dataset'] and r['method']==c['method'] and r['repeat']==rep]
            for r in chosen:
                folder=Path(r['folder']);r['command']=f.command(inputs[c['dataset']],c['method'],binaries[r['variant']],suite['config'],folder)
                try:
                    r['measurement']=f.execute(r['command'],folder,time.perf_counter()+suite['timeout_seconds']);r['status']=r['measurement']['status'];r['inventory']=f.inventory(folder)
                    if r['status']=='success':r['signature']=signature(folder)
                except Exception as e:r.update(status='failed',error=repr(e))
                f.dump(out/'attempts.json',rows)
            by={r['variant']:r for r in chosen};a,b=[by[v] for v in binaries]
            equal=all(r['status']=='success' for r in chosen) and a['signature']==b['signature']
            if reference is None and equal:reference=a['signature']
            equal=equal and a.get('signature')==reference
            pair=dict(**c,repeat=rep,warmup=rep==0,exact=equal,statuses={v:r['status'] for v,r in by.items()})
            if equal:
                for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                    x,y=[r['measurement'][k] for r in [a,b]];pair[k+'_ratio']=y/x if x and y else None
            pairs.append(pair);f.dump(out/'pairs.json',pairs);print(pair,flush=True)
            if not equal:break
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells=[])
    for c in cells:
        pp=[r for r in pairs if r['dataset']==c['dataset'] and r['method']==c['method'] and not r['warmup']]
        entry=dict(**c,pairs=len(pp),exact=sum(r['exact'] for r in pp))
        if len(pp)==count(c) and all(r['exact'] for r in pp):
            for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                vv=[r[k+'_ratio'] for r in pp if r[k+'_ratio'] is not None];entry[k+'_ratio']=statistics.median(vv) if vv else None
        summary['cells'].append(entry)
    if all(r['status']=='success' for r in rows) and all(r['exact'] for r in pairs):
        summary['aggregate_wall_ratio']=math.exp(statistics.mean(math.log(r['wall_seconds_ratio']) for r in summary['cells']))
        summary['gate']=summary['aggregate_wall_ratio']<=.97 and all(r['wall_seconds_ratio']<=1.05 and r['process_peak_rss_bytes_ratio']<=1.10 for r in summary['cells'])
    f.dump(out/'summary.json',summary)
    assert all(r['status']=='success' for r in rows) and all(r['exact'] for r in pairs),'Failed/unequal/unrun slots retained'
    assert all(f.engine(b)==engines[v] for v,b in binaries.items())
    assert all(f.sha(q)==h for q,h in protocol['scripts'].items())
    print(summary,flush=True)

if __name__=='__main__':main()
