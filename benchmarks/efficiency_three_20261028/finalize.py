"""Audit after every serial workflow finishes; never overlap timing and audits."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');p.add_argument('--epoch',default='v1');o=p.parse_args()
if not o.run:
    required=['gc-verification/summary.json','product-check/summary.json','gc-large-check/receipt.json']
    while not all((BASE/name).exists() for name in required):time.sleep(20)
    command=[sys.executable,'/opt/benchmark/user/repos/aioi/benchmarks/performance_round2_20261023/run_serial.py',sys.executable,str(Path(__file__).resolve()),'--run','--epoch',o.epoch]
    raise SystemExit(subprocess.call(command))
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
assert json.loads((BASE/'gc-verification/summary.json').read_text())['passed']
assert json.loads((BASE/'product-check/summary.json').read_text())['passed']
assert json.loads((BASE/'gc-large-check/receipt.json').read_text())['exit_code']==0
out=BASE/('finalization-'+o.epoch);out.mkdir(exist_ok=False);receipts=[]
for name in ['freeze_helpers','audit_remote','audit','readout']:
    command=[sys.executable,str(HERE/(name+'.py'))];start=time.monotonic()
    with (out/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(name=name,command=command,exit_code=r.returncode,wall_seconds=time.monotonic()-start));(out/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    print(name,r.returncode,flush=True);r.check_returncode()
(out/'summary.json').write_text(json.dumps(dict(passed=True,commands=receipts),indent=2)+'\n')
