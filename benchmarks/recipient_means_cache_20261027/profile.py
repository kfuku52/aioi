"""Separate instrumented diagnosis; never mix these timings with paired series."""
from collections import Counter
import os
from pathlib import Path
import sys
import time

from run import CELLS, ROOT, f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1'
out=ROOT/'benchmarks/results/recipient-means-cache-20261027/post-profile'
out.mkdir(parents=True,exist_ok=False)
binaries={v:ROOT/('build-recipient-means-'+v+'-20261027/recipient_means_driver') for v in ['baseline','candidate']}
f.dump(out/'protocol.json',dict(cells=CELLS,engines={v:f.engine(b) for v,b in binaries.items()},
    host=f.host(),script_sha256=f.sha(Path(__file__)),instrumented=True,scope='One diagnostic process per cell and variant'))
rows=[]
for i,c in enumerate(CELLS):
    for v,b in binaries.items():
        folder=out/'runs'/f'{i:02d}-{v}'
        row=dict(cell=c['id'],variant=v,command=[str(b)]+c['args']+['1'])
        try:
            row['measurement']=f.execute(row['command'],folder,time.perf_counter()+120)
            row['status']=row['measurement']['status']
            if row['status']=='success':row['result']=f.read(folder/'stdout.log')
            row['inventory']=f.inventory(folder)
        except Exception as e:row.update(status='failed',error=repr(e))
        rows.append(row);f.dump(out/'attempts.json',rows)
checks=[]
for c in CELLS:
    a,b=[next(r for r in rows if r['cell']==c['id'] and r['variant']==v) for v in binaries]
    ok=all(r['status']=='success' for r in [a,b])
    x=dict(cell=c['id'],success=ok)
    if ok:
        x['exact_scores']=a['result']['scores']==b['result']['scores']
        for v,r in [('baseline',a),('candidate',b)]:
            p=r['result']['profile']
            x[v]=dict(recipient_calls=p['counters']['dtl_recipient_calls'],joins=p['counters']['dtl_joins'],
                recipient_seconds=p['phases']['dtl_recipient_aggregation']['exclusive_seconds'],
                linear_solve_seconds=p['phases']['dtl_linear_solve']['inclusive_seconds'])
    checks.append(x)
f.dump(out/'summary.json',dict(planned=len(CELLS)*2,statuses=dict(Counter(r['status'] for r in rows)),checks=checks))
assert all(r['success'] and r['exact_scores'] for r in checks)
print(checks,flush=True)
