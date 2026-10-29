"""Complete causal diagnostics, all-five refresh and read-only raw-data audit."""
import os
import subprocess
import sys
from study import ROOT,HERE,OUT,f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
rate=f.read(OUT/'confirmation-rate/summary.json')['variants']['rate']
if all(rate[m]['passes'] for m in ['DTL','DTLX']):
    raise SystemExit('Rate candidate passed both original gates: ordinary CMake/reference/sanitizer adoption checks are required next')
out=OUT/'post';out.mkdir(parents=True,exist_ok=False)
commands=[
    [sys.executable,str(HERE/'run.py'),'--directory',str(OUT/'profile'),
     '--variants','baseline','eta','capacity','--repeats','0','--large','--profile'],
    [sys.executable,str(HERE/'standing.py'),'--aioi',str(ROOT/'build-dp-reuse-cache-baseline-20261027/aioi')],
    [sys.executable,str(HERE/'audit.py')]]
receipt=[]
for i,cmd in enumerate(commands):
    with (out/(str(i)+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    receipt.append(dict(command=cmd,exit_code=r.returncode));f.dump(out/'commands.json',receipt)
    print('post',i,r.returncode,flush=True);r.check_returncode()
