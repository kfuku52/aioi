"""Publish only complete audited evidence, retaining prior failures."""
import os
import subprocess
import time
from run import ROOT,HERE,BASE,f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
receipts=f.read(BASE/'finish/commands.json')
assert len(receipts)==9 and all(r['exit_code']==0 for r in receipts)
out=BASE/'report';out.mkdir();receipts=[]
binary=BASE/'gradient-probe-baseline';folder=BASE/'gradient-probe-validation'
measurement=f.execute([str(binary)],folder,time.perf_counter()+30)
assert measurement['status']=='success'
f.dump(BASE/'gradient-probe-validation.json',dict(engine=f.engine(binary),measurement=measurement,inventory=f.inventory(folder),
    source_sha256=f.sha(HERE/'gradient_probe.cpp'),note='Baseline-only boundary derivative convergence diagnostic; no speed claim'))
for i,name in enumerate(['audit.py','readout.py']):
    command=['python3',str(HERE/name)]
    with (out/f'{i}.log').open('w') as log:r=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=r.returncode));f.dump(out/'commands.json',receipts)
    if r.returncode:raise SystemExit(r.returncode)
print('Audited report complete',flush=True)
