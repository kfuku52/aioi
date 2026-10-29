"""Run registered primary and scale panels serially; keep every stage result."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('--epoch',default='v1');o=p.parse_args()
paths={v:str(OUT/('build-v2' if v=='adaptive' else 'build-')/v/'aioi') for v in ['baseline','stream','means','adaptive']}
for path in paths.values():assert Path(path).is_file()
(OUT/'engine-paths.json').write_text(json.dumps(paths,indent=2)+'\n')
stages=[['checks.py'],['probe.py','--epoch','v3'],['measure.py','--panel','complete','--epoch',o.epoch],['measure.py','--panel','prefix','--epoch',o.epoch],['measure.py','--panel','large-sequence','--epoch',o.epoch],['five.py'],['measure.py','--panel','scale','--epoch',o.epoch]]
rows=[]
for i,args in enumerate(stages):
    command=[sys.executable,str(HERE/args[0]),*args[1:]]
    row=dict(stage=i,command=command,status='running');rows.append(row);(OUT/('pipeline-'+o.epoch+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
    started=time.monotonic()
    with (OUT/f'pipeline-{o.epoch}-{i}.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    row.update(status='success' if r.returncode==0 else 'failed',exit_code=r.returncode,wall_seconds=time.monotonic()-started)
    (OUT/('pipeline-'+o.epoch+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
    print(i,args,row['status'],flush=True)
    if r.returncode:raise SystemExit(r.returncode)
