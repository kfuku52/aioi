#!/usr/bin/env python3
"""Execute dependent study stages under one caller-owned serial lock."""
from pathlib import Path
import json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
stage=sys.argv[1]
commands={'initial':[['python3',str(HERE/'verify.py')],['python3',str(HERE/'probe_check.py')],['python3',str(HERE/'measure.py'),'first']],
'confirmation':[['python3',str(HERE/'measure.py'),'confirmation']],
'deep':[['python3',str(HERE/'measure.py'),'confirmation'],['python3',str(HERE/'build.py'),'--sanitizers'],['python3',str(HERE/'verify.py'),'--sanitizers'],['python3',str(HERE/'real_build.py')],['python3',str(HERE/'followup.py'),'followup-first']],
'sanitizers':[['python3',str(HERE/'build.py'),'--sanitizers'],['python3',str(HERE/'verify.py'),'--sanitizers']],
'real':[['python3',str(HERE/'real_build.py')],['python3',str(HERE/'followup.py'),'followup-first']]}[stage]
folder=OUT/'stage-attempts'/(stage+'-'+str(time.time_ns()));folder.mkdir(parents=True)
rows=[]
for command in commands:
    start=time.perf_counter();result=subprocess.run(command,check=False);rows.append(dict(command=command,exit_code=result.returncode,wall_seconds=time.perf_counter()-start));(folder/'commands.json').write_text(json.dumps(rows,indent=2)+'\n')
    if result.returncode:raise SystemExit(result.returncode)
