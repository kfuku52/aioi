"""Independent confirmation and regressions for the small entry-limit fix."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
DATA=Path('/opt/benchmark/user/repos/aioi');BASE=DATA/'benchmarks/results/efficiency-three-20261028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=BASE/'gc-verification';OUT.mkdir(exist_ok=False);receipts=[]
def run(name,args):
    command=list(map(str,args));start=time.monotonic()
    with (OUT/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(name=name,command=command,exit_code=r.returncode,wall_seconds=time.monotonic()-start));(OUT/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    print(name,r.returncode,flush=True);r.check_returncode()
run('confirm-dna',[sys.executable,HERE/'measure.py','--panel','dna50','--epoch','gc-confirm','--variants','baseline','gc'])
run('profile-dna',[sys.executable,HERE/'measure.py','--panel','dna50','--epoch','gc-confirm','--variants','baseline','gc','--profile'])
run('prefix',[sys.executable,HERE/'measure.py','--panel','prefix','--epoch','gc-confirm','--variants','baseline','gc'])
run('sequence',[sys.executable,HERE/'measure.py','--panel','large-sequence','--epoch','gc-confirm','--variants','baseline','gc'])
run('legacy-aa',[sys.executable,HERE/'measure.py','--panel','legacy-aa','--epoch','gc-confirm','--variants','baseline','gc'])
run('references',[sys.executable,HERE/'build.py','gc','--reference-only','--epoch','gc-refs','--source','gc-source'])
run('sanitizers',[sys.executable,HERE/'build.py','gc','--sanitize','--epoch','gc-safe','--source','gc-source'])
# Reuse only previously verified GeneRax execution keys from the same epoch.
folder=BASE/'five/gc';folder.mkdir(exist_ok=False)
run('five',[sys.executable,DATA/'benchmarks/generax/fair_compare.py','--aioi',BASE/'build-gc/gc/aioi','--generax',DATA/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--suite',BASE/'five-suite.json','--directory',folder,'--cache',BASE/'five-cache','--no-import'])
(OUT/'summary.json').write_text(json.dumps(dict(passed=True,commands=len(receipts),independent_confirmation=True),indent=2)+'\n')
