"""Paired complete DL/DTL/DTLX inference on two metadata-selected saved inputs."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

from run import ROOT, HERE, f
from cli import strip_accounting

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
out=ROOT/'benchmarks/results/recipient-means-cache-20261027/transfer-cli'
out.mkdir(parents=True,exist_ok=False)
suite=f.read(HERE/'cli_transfer_suite.json')
cfg=f.read(HERE/'five_suite.json')
all_data={d['id']:d for d in f.datasets(cfg)}
data=[all_data[i] for i in suite['dataset_ids']]
binaries={v:ROOT/('build-recipient-means-'+v+'-20261027/aioi') for v in ['baseline','candidate']}
engines={v:f.engine(b) for v,b in binaries.items()}
f.dump(out/'protocol.json',dict(suite=suite,config=cfg,data=data,engines=engines,host=f.host(),
    source_sha256={str(q):f.sha(q) for q in [Path(__file__),HERE/'cli.py',HERE/'cli_transfer_suite.json']},
    excluded_resource_keys=['arguments','runtime.seconds','runtime.peak_rss_bytes','DTL_rate_cache_peak_accounted_bytes','accounted_bytes','peak_accounted_bytes']))

def signature(folder):
    files={p.name:p for p in folder.glob('aioi.*') if p.is_file()}
    required={'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl'}
    assert required.issubset(files)
    result={}
    for name,p in files.items():
        if name in ['aioi.run.json','aioi.diagnostics.json']:
            doc=f.read(p);assert doc['status']=='success' and doc['exit_code']==0
            assert abs(doc['final_reconciliation_log_difference'])<=1e-7
            doc.pop('arguments',None);doc['runtime'].pop('seconds',None);doc['runtime'].pop('peak_rss_bytes',None)
            result[name]=f.digest(strip_accounting(doc))
        else:result[name]=f.sha(p)
    return result

rows=[];pairs=[]
cells=[dict(dataset=d['id'],method=m) for d in data for m in suite['methods']]
for i,c in enumerate(cells):
    for rep in range(suite['repeats']+1):
        for v in (list(binaries) if (i+rep)%2==0 else list(reversed(binaries))):
            rows.append(dict(**c,repeat=rep,warmup=rep==0,variant=v,status='not-run',folder=str(out/'runs'/f'{i:02d}-{rep}-{v}')))
f.dump(out/'attempts.json',rows)
for i,c in enumerate(cells):
    reference=None
    for rep in range(suite['repeats']+1):
        selected=[r for r in rows if r['dataset']==c['dataset'] and r['method']==c['method'] and r['repeat']==rep]
        for r in selected:
            folder=Path(r['folder']);r['command']=f.command(all_data[c['dataset']],c['method'],binaries[r['variant']],cfg,folder)
            try:
                r['measurement']=f.execute(r['command'],folder,time.perf_counter()+60);r['status']=r['measurement']['status']
                r['inventory']=f.inventory(folder)
                if r['status']=='success':r['signature']=signature(folder)
            except Exception as e:r.update(status='failed',error=repr(e))
            f.dump(out/'attempts.json',rows)
        by={r['variant']:r for r in selected}
        exact=all(r['status']=='success' for r in selected) and by['baseline']['signature']==by['candidate']['signature']
        if reference is None and exact:reference=by['baseline']['signature']
        exact=exact and reference==by['baseline'].get('signature')
        pair=dict(**c,repeat=rep,warmup=rep==0,exact=exact,statuses={v:r['status'] for v,r in by.items()})
        if exact:
            for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                a,b=[by[v]['measurement'][k] for v in binaries];pair[k+'_ratio']=b/a if a and b else None
        pairs.append(pair);f.dump(out/'pairs.json',pairs)
        if not exact:break
summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells=[])
for c in cells:
    pp=[r for r in pairs if r['dataset']==c['dataset'] and r['method']==c['method'] and not r['warmup']]
    entry=dict(**c,pairs=len(pp),exact=sum(r['exact'] for r in pp))
    if len(pp)==suite['repeats'] and all(r['exact'] for r in pp):
        for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
            vv=[r[k+'_ratio'] for r in pp if r[k+'_ratio'] is not None]
            entry[k+'_ratio']=statistics.median(vv) if vv else None
    summary['cells'].append(entry)
f.dump(out/'summary.json',summary)
assert all(r['status']=='success' for r in rows) and all(r['exact'] for r in pairs)
assert all(f.engine(b)==engines[v] for v,b in binaries.items())
print(summary,flush=True)
