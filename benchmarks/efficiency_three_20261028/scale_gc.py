"""Check whether the diagnosed fix resolves the existing64-tip AA timeout."""
import json
import os
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
folder=BASE/'gc-large-check';folder.mkdir(exist_ok=False)
command=[sys.executable,str(HERE/'measure.py'),'--panel','scale','--cell','aa-g64-n1000','--epoch','gc-large','--variants','baseline','gc']
with (folder/'runner.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
(folder/'receipt.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode,limits='Descriptive one-repeat,120s watchdog; keep all failures/timeouts. A censored baseline cannot yield a completed-time ratio.'),indent=2)+'\n')
print('gc-large',r.returncode,flush=True)
r.check_returncode()
