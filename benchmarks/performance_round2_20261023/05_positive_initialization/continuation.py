#!/usr/bin/env python3
"""Root-owned continuation; acquire run_serial once around this whole script."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py without nested locking.'
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
commands=[]
assert not (OUT/'continuation-commands.json').exists(), 'Preserve completed/partial prior continuation.'
for args in [['confirmation.py','--series','2','--duration-scale','5'],['build.py','--sanitizers'],['run.py','--verify','--sanitizers'],['reference_validation.py']]:
    command=['python3',str(HERE/args[0]),*args[1:]];start=time.time();print(json.dumps({'starting':command}),flush=True)
    result=subprocess.run(command,check=False)
    commands.append({'command':command,'returncode':result.returncode,'start_unix':start,'wall_s':time.time()-start,'script_sha256':hashlib.sha256((HERE/args[0]).read_bytes()).hexdigest()})
    (OUT/'continuation-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if result.returncode:raise SystemExit(result.returncode)
    if args[0]=='confirmation.py':
        first={row['cell']:row for row in json.loads((OUT/'series-1/summary.json').read_text())}
        second={row['cell']:row for row in json.loads((OUT/'series-2/summary.json').read_text())}
        assert first.keys()==second.keys() and len(first)==28
        confirmed=[key for key in first if first[key]['median_paired_wall_ratio']<=.95 and second[key]['median_paired_wall_ratio']<=.95]
        regressions=[key for key in second if second[key]['median_paired_wall_ratio']>1.03]
        assessment={'confirmed_five_percent_cells':confirmed,'confirmation_regression_over_three_percent_cells':regressions,'not_a_final_adoption_decision':True}
        (OUT/'confirmation-assessment.json').write_text(json.dumps(assessment,indent=2)+'\n')
        if not confirmed or regressions:
            print(json.dumps({'status':'confirmation_gate_failed','remaining_validation':'not_run','assessment':assessment}),flush=True)
            raise SystemExit(3)
