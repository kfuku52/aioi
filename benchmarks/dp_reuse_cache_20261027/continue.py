"""Run dependent confirmation stages sequentially under the same serial lock."""
import os
import subprocess
import sys
from study import ROOT,HERE,OUT,f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
out=OUT/'continuation';out.mkdir(parents=True,exist_ok=False)
receipt=[]
for name in ['confirm.py','confirm_rate.py','post.py']:
    command=[sys.executable,str(HERE/name)]
    with (out/(name+'.log')).open('w') as log:r=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    receipt.append(dict(command=command,exit_code=r.returncode));f.dump(out/'commands.json',receipt)
    print(name,r.returncode,flush=True);r.check_returncode()
