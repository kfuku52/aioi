"""Separate timing-enabled mechanism checks; never pool with primary times."""
import json
import os
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
commands=[['--panel','prefix','--cell','aa-g64-n1000'],['--panel','dna50']]
records=[]
for index,args in enumerate(commands):
    command=[sys.executable,str(HERE/'measure.py'),*args,'--epoch','mechanism','--profile']
    with (BASE/('diagnostic-'+str(index)+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    records.append(dict(command=command,exit_code=r.returncode));(BASE/'diagnostic-commands.json').write_text(json.dumps(records,indent=2)+'\n');r.check_returncode()
print('Timing-enabled diagnostics complete; exact science comparison retained',flush=True)
