"""Fresh bounded whole-command large-input controls; no censored speed ratios."""
import os
from pathlib import Path
import sys
import time
from study import ROOT,OUT,f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
out=OUT/'scale';out.mkdir(parents=True,exist_ok=False)
suite=f.read(ROOT/'benchmarks/large_runtime_20261027/scale_suite.json')
cells=f.datasets(suite);binary=ROOT/'build-dp-reuse-cache-baseline-20261027/aioi'
engine=f.engine(binary)
protocol=dict(cells=cells,engine=engine,configurations={'baseline':[128,64],'capacity':[512,256]},
              methods=['DTL','DTLX'],whole_command_seconds=60,repetitions=1,
              max_evaluations=1000000000,max_rounds=100,spr_radius=5,candidate_refinements=24,
              input_sha256={d['id']:{k:f.sha(v) for k,v in d['paths'].items()} for d in cells},
              sequence='DNA JC100',threads=1,progress_interval_seconds=30,
              scope='Existing registered size-stress inputs; timeout is censored, never a completion time',
              script_sha256=f.sha(Path(__file__)))
f.dump(out/'protocol.json',protocol)
rows=[dict(cell=d['id'],method=m,variant=v,status='not-run') for i,d in enumerate(cells)
      for m in ['DTL','DTLX'] for v in (['baseline','capacity'] if i%2==0 else ['capacity','baseline'])]
f.dump(out/'attempts.json',rows)
for number,row in enumerate(rows):
    d=next(d for d in cells if d['id']==row['cell']);p=d['paths'];root,inside=protocol['configurations'][row['variant']]
    folder=out/'runs'/str(number)
    args=[str(binary),'infer','--species-tree',p['species'],'--gene-tree',p['initial'],
          '--alignment',p['alignment'],'--mapping',p['mapping'],'--datatype','dna','--model','JC',
          '--reconciliation',row['method'],'--parameter-mode','ml','--root-search','all','--root-support','off',
          '--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-rounds','100',
          '--max-evaluations','1000000000','--threads','1','--seed','0','--root-cache-mib',str(root),
          '--inside-cache-mib',str(inside),'--progress-log',str(folder/'progress.jsonl'),
          '--progress-interval','30','--prefix',str(folder/'aioi')]
    if row['method']=='DTLX':args+=['--x-rate','auto']
    row.update(command=args,status='running');f.dump(out/'attempts.json',rows)
    row['measurement']=f.execute(args,folder,time.perf_counter()+60);row['status']=row['measurement']['status']
    row['inventory']=f.inventory(folder);f.dump(out/'attempts.json',rows)
    print(number+1,'/',len(rows),row['cell'],row['method'],row['variant'],row['status'],flush=True)
assert f.engine(binary)==engine
from collections import Counter
f.dump(out/'summary.json',dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),rows=rows))
