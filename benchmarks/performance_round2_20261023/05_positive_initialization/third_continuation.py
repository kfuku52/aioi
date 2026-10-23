#!/usr/bin/env python3
"""Root-owned final confirmation; reject on failure without further timing retries."""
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
assert not (OUT/'third-continuation-commands.json').exists(), 'Preserve completed/partial prior continuation.'
for args in [['third.py','--series','3','--duration-scale','10'],['build.py','--sanitizers'],['run.py','--verify','--sanitizers'],['reference_validation.py']]:
    command=['python3',str(HERE/args[0]),*args[1:]];start=time.time();print(json.dumps({'starting':command}),flush=True)
    result=subprocess.run(command,check=False)
    commands.append({'command':command,'returncode':result.returncode,'start_unix':start,'wall_s':time.time()-start,'script_sha256':hashlib.sha256((HERE/args[0]).read_bytes()).hexdigest()})
    (OUT/'third-continuation-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if result.returncode:raise SystemExit(result.returncode)
    if args[0]=='third.py':
        summaries=[{row['cell']:row for row in json.loads((OUT/f'series-{i}/summary.json').read_text())} for i in [1,2,3]]
        assert all(summaries[0].keys()==s.keys() for s in summaries) and len(summaries[0])==28
        confirmed=[key for key in summaries[0] if all(s[key]['median_paired_wall_ratio']<=.95 for s in summaries)]
        regressions=[key for key in summaries[2] if summaries[2][key]['median_paired_wall_ratio']>1.03]
        passed=bool(confirmed) and not regressions
        assessment={'status':'timing_pass_reference_and_SAN_pending' if passed else 'rejected','confirmed_five_percent_cells_all_three_series':confirmed,'third_regression_over_three_percent_cells':regressions,'not_a_final_adoption_decision':True,'third_registration_sha256':hashlib.sha256((ROOT/'docs/performance_round2_20261023/05_positive_initialization/third-registration.md').read_bytes()).hexdigest()}
        (OUT/'third-assessment.json').write_text(json.dumps(assessment,indent=2)+'\n')
        if not passed:
            print(json.dumps({'status':'rejected','remaining_validation':'not_run','assessment':assessment}),flush=True)
            raise SystemExit(3)
