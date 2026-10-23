#!/usr/bin/env python3
"""Keep the common serialization lock for build, correctness, and first series."""
from pathlib import Path
import json
import os
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py without nested locking.'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
commands=[]
for args in [['build.py'],['run.py','--verify'],['run.py','--series','1']]:
    command=['python3',str(HERE/args[0]),*args[1:]]
    start=time.time();print(json.dumps({'starting':command}),flush=True)
    result=subprocess.run(command,check=False)
    commands.append({'command':command,'returncode':result.returncode,'start_unix':start,'wall_s':time.time()-start})
    (OUT/'first-pass-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if result.returncode: raise SystemExit(result.returncode)
