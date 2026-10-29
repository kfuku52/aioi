"""Refresh the unchanged all-five standing panel with an explicit executable."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from study import ROOT,HERE,OUT,f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('--aioi',type=Path,required=True);o=p.parse_args()
out=OUT/'standing';out.mkdir(parents=True,exist_ok=False)
suite=f.read(ROOT/'benchmarks/generax/fair_suite.json');suite['timing_epoch']='dp-reuse-cache-20261027-final-standing'
f.dump(out/'suite.json',suite)
env=dict(os.environ);env['PYTHONPATH']=str(ROOT/'.bench-deps/dtlx-python')+os.pathsep+str(ROOT/'.bench-deps/python')
python='/opt/benchmark/python/bin/python3'
commands=[[sys.executable,str(ROOT/'benchmarks/generax/fair_compare.py'),'--aioi',str(o.aioi.resolve()),
           '--suite',str(out/'suite.json'),'--directory',str(out/'panel'),'--cache',str(out/'cache'),'--no-import'],
          [python,str(ROOT/'benchmarks/dtlx_speed_validation_20261027/verify_five.py'),'--panel',str(out/'panel'),
           '--output',str(out/'audit.json')]]
receipt=[]
for i,cmd in enumerate(commands):
    with (out/(str(i)+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    receipt.append(dict(command=cmd,exit_code=r.returncode));f.dump(out/'commands.json',receipt)
    print('standing',i,r.returncode,flush=True);r.check_returncode()
