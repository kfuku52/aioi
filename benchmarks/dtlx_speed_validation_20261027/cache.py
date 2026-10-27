"""Test explicit cache budgets on the same frozen baseline binary."""
import argparse
from collections import Counter
import os
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
binary=ROOT/'build-dtlx-speed-baseline-20261027/dtlx_speed_driver'
cells=[dict(id='s128-g128-roots',args=['128','128','balanced','roots','16','2','.3']),
       dict(id='s1000-g1000-nni',args=['1000','1000','balanced','nni','32','1','.3']),
       dict(id='s1000-g1000-roots',args=['1000','1000','balanced','roots','16','1','.3']),
       dict(id='s1000-g10000-roots',args=['1000','10000','balanced','roots','4','1','.3'])]
budgets={'default':['128','64'],'larger':['512','256']}
protocol=dict(cells=cells,budgets=budgets,engine=f.engine(binary),host=f.host(),warmups=1,repeats=7,
    timeout_seconds=120,scope='Fixed candidate reconciliation work; no full ML claim',
    exact=['scores','evaluations'],script_sha256=f.sha(Path(__file__)))
f.dump(out/'protocol.json',protocol)
rows=[];pairs=[]
for i,cell in enumerate(cells):
    for rep in range(8):
        for variant in (list(budgets) if (i+rep)%2==0 else list(reversed(budgets))):
            rows.append(dict(cell=cell['id'],repeat=rep,variant=variant,warmup=rep==0,status='not-run'))
f.dump(out/'attempts.json',rows)
for i,cell in enumerate(cells):
    for rep in range(8):
        chosen=[r for r in rows if r['cell']==cell['id'] and r['repeat']==rep]
        for row in chosen:
            folder=out/'runs'/f'{i:02d}-{rep}-{row["variant"]}'
            command=[str(binary)]+cell['args']+budgets[row['variant']]+['0']
            row.update(command=command,status='running');f.dump(out/'attempts.json',rows)
            try:
                row['measurement']=f.execute(command,folder,time.perf_counter()+120);row['status']=row['measurement']['status']
                if row['status']=='success':row['result']=f.read(folder/'stdout.log')
                row['inventory']=f.inventory(folder)
            except Exception as e:row.update(status='failed',error=repr(e))
            f.dump(out/'attempts.json',rows)
        by={r['variant']:r for r in chosen};pair=dict(cell=cell['id'],repeat=rep,warmup=rep==0)
        pair['exact']=all(r['status']=='success' for r in chosen) and all(by['default']['result'][k]==by['larger']['result'][k] for k in ['scores','evaluations'])
        if pair['exact']:
            for key in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                a,b=[by[v]['measurement'][key] for v in ['default','larger']]
                pair[key+'_ratio']=b/a if a and b else None
        pairs.append(pair);f.dump(out/'pairs.json',pairs);print(pair,flush=True)
summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
for cell in cells:
    chosen=[r for r in pairs if r['cell']==cell['id'] and not r['warmup']]
    entry=dict(pairs=len(chosen),exact=sum(r['exact'] for r in chosen))
    if all(r['exact'] for r in chosen):
        for key in ['wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
            values=[r[key] for r in chosen if r[key] is not None];entry[key]=statistics.median(values) if values else None
    summary['cells'][cell['id']]=entry
f.dump(out/'summary.json',summary)
assert all(r['exact'] for r in pairs),'Incomplete/unequal rows preserved'
assert f.engine(binary)==protocol['engine']
assert f.sha(Path(__file__))==protocol['script_sha256']
