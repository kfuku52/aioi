"""Read only this study's small remote receipts/log tails."""
import json
import subprocess
from pathlib import Path
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
jobs=[]
for p in BASE.glob('shiro-submit-*.json'):
    d=json.loads(p.read_text());jobs.append(d['stdout'].strip())
program="""import json,pathlib,subprocess
p=pathlib.Path('/opt/benchmark/compute/benchmark_work/aioi-efficiency-three-20261028')
files={x.name:x.stat().st_size for x in p.iterdir() if x.is_file()}
logs={x.name:'\\n'.join(x.read_text(errors='replace').splitlines()[-6:]) for x in p.glob('*.log')}
jobs=[]
for job in JOBS:
 r=subprocess.run(['qstat','-j',job],stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=15);jobs.append(dict(id=job,active=r.returncode==0,detail=r.stdout[-1200:]))
print(json.dumps(dict(files=files,file_count=len(files),logs=logs,jobs=jobs),indent=2))
"""
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','compute.example.invalid','python3','-'],input='JOBS='+repr(jobs)+'\n'+program,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=60)
r.check_returncode();d=json.loads(r.stdout);(BASE/'shiro-status.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
