"""Independent rate-score confirmation, retaining short-command timing variance."""
from collections import Counter
import copy
from pathlib import Path
import os
import statistics
import time
from study import ROOT,OUT,f
import importlib.util
_spec=importlib.util.spec_from_file_location('dp_reuse_cache_runner',Path(__file__).with_name('run.py'))
_runner=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_runner)
signature,summarize=_runner.signature,_runner.summarize

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
out=OUT/'confirmation-rate';out.mkdir(parents=True,exist_ok=False)
registration=f.read(OUT/'registration.json');screen=f.read(OUT/'screen/attempts.json')
configs=['baseline','rate'];cells=registration['cells']
repeats={}
for cell in cells:
    for method in ['DTL','DTLX']:
        times=[r['measurement']['wall_seconds'] for r in screen if r['cell']==cell['id'] and r['method']==method and r['variant']=='baseline' and not r['warmup'] and r['status']=='success']
        assert len(times)==3
        # Baseline-only calibration chooses replication, never input inclusion.
        repeats[cell['id']+'|'+method]=35 if statistics.median(times)<.25 else 7
binaries={'baseline':ROOT/'build-dp-reuse-cache-baseline-20261027/aioi','rate':OUT/'engines/rate/aioi'};engines={v:f.engine(b) for v,b in binaries.items()}
protocol=dict(registration=registration,cells=cells,variants=configs,repeats_by_cell_model=repeats,
              baseline_only_replication_rule='35 if initial baseline median<0.25s, else7; fresh warmup1',
              engines=engines,selection='Prospective confirmation of the low-RAM scalar-score candidate after initial screening; all inputs/models retained',
              script_sha256=f.sha(Path(__file__)))
f.dump(out/'protocol.json',protocol)
rows=[]
for i,cell in enumerate(cells):
    for method in ['DTL','DTLX']:
        for rep in range(repeats[cell['id']+'|'+method]+1):
            for v in (configs if (i+rep)%2==0 else list(reversed(configs))):
                rows.append(dict(cell=cell['id'],method=method,variant=v,repeat=rep,warmup=rep==0,status='not-run'))
f.dump(out/'attempts.json',rows)
for number,row in enumerate(rows):
    original=next(r for r in screen if all(r[k]==row[k] for k in ['cell','method','variant']) and r['repeat']==0)
    folder=out/'runs'/f'{number:04d}-{row["variant"]}-{row["method"]}'
    args=list(original['command']);args[args.index('--prefix')+1]=str(folder/'aioi')
    row.update(command=args,status='running');f.dump(out/'attempts.json',rows)
    try:
        row['measurement']=f.execute(args,folder,time.perf_counter()+registration['deadline_seconds']);row['status']=row['measurement']['status']
        if row['status'] in ['success','partial']:
            row['signature'],row['resources']=signature(folder)
            run=f.read(folder/'aioi.run.json');row['search']=run['search'];row['scores']=run['scores']
        row['inventory']=f.inventory(folder)
    except Exception as error:row.update(status='failed',error=repr(error))
    f.dump(out/'attempts.json',rows)
    print(number+1,'/',len(rows),row['cell'],row['method'],row['variant'],row['status'],flush=True)
pairs,summary=summarize(rows,configs,cells);f.dump(out/'pairs.json',pairs);f.dump(out/'summary.json',summary)
assert all(f.engine(b)==engines[v] for v,b in binaries.items())
print({m:q.get('wall_geomean_ratio') for m,q in summary['variants']['rate'].items()},flush=True)
