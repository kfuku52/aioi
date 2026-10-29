"""Run final exact validation, two performance series, standing panel and sanitizers."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from run import ROOT,HERE,BASE,f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
assert all(r['exit_code']==0 for r in f.read(BASE/'final-v4c-release/commands.json'))
assert len(f.read(BASE/'final-v4c-release/commands.json'))==2
build=ROOT/'build-recurrence-release-v4-20261027'
engine=BASE/'engines/abcd4';engine.mkdir()
shutil.copy2(build/'aioi',engine/'aioi');shutil.copy2(build/'libaioi_core.a',engine/'libaioi_core.a')
f.dump(engine/'commands.json',[])
commands=[['python3',str(HERE/'build.py'),'abcd4','--drivers-only'],
 ['python3',str(HERE/'validate.py'),'abcd4']]
for series in ['pilot','confirmation']:
    commands.append(['python3',str(HERE/'run_ci.py'),'--variant','abcd4','--directory',str(BASE/('abcd4-'+series))])
for series in ['pilot','confirmation']:
    commands.append(['python3',str(HERE/'full_cli_long.py'),'--variant','abcd4','--candidate',str(build/'aioi'),'--directory',str(BASE/('final-cli-long-'+series))])
suite=f.read(ROOT/'benchmarks/generax/fair_suite.json')
suite.update(description='Recurrence fast paths A/B/C/D isolated final v4 prototype; unchanged standing112/20/all-five; new serial measurements, no imported timing',timing_epoch='recurrence-fastpaths-final-v4-20261027',methods=list(f.METHODS))
f.dump(HERE/'five_suite.json',suite)
commands += [['python3',str(ROOT/'benchmarks/generax/fair_compare.py'),'--suite',str(HERE/'five_suite.json'),'--aioi',str(build/'aioi'),'--cache',str(BASE/'five-cache'),'--directory',str(BASE/'five'),'--no-import'],
 [str(Path('/opt/benchmark/python/bin/python3')),str(ROOT/'benchmarks/sequence_performance_20261026/verify_five.py'),'--panel',str(BASE/'five'),'--output',str(BASE/'five-audit.json')],
 ['python3',str(HERE/'final_build.py'),'sanitize','--variant','abcd4','--epoch','v4']]
receipts=[];dest=BASE/'finish';dest.mkdir()
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/dtlx-python')+':'+str(ROOT/'.bench-deps/python'))
for i,command in enumerate(commands):
    print('START',i,command,flush=True)
    with (dest/f'{i}.log').open('w') as log:r=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=r.returncode));f.dump(dest/'commands.json',receipts)
    print('END',i,'exit',r.returncode,flush=True)
    if r.returncode:raise SystemExit(r.returncode)
