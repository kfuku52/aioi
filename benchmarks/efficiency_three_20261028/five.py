"""Refresh every proposal's common five-method cohort with strict reuse."""
import json
import os
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DATA=Path('/opt/benchmark/user/repos/aioi')
BASE=DATA/'benchmarks/results/efficiency-three-20261028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
sys.path.insert(0,str(DATA/'benchmarks/generax'))
import fair_compare as fair
paths=json.loads((BASE/'engine-paths.json').read_text())
suite=json.loads((ROOT/'benchmarks/memory_budget_audit_20261027/five_suite.json').read_text())
for source in suite['sources']:source['directory']=str(DATA/source['directory'])
suite['timing_epoch']='efficiency-three-20261028-common-v1'
suite['description']='Prespecified existing standing112-input/20-family/all-five cohort, all three isolated proposals plus exact baseline. New common timing epoch; GeneRax reuse only within this study with verified identical keys and inventories.'
(BASE/'five-suite.json').write_text(json.dumps(suite,indent=2)+'\n')
datasets=fair.datasets(suite)
assert len(datasets)==112 and len({d['family'] for d in datasets})==20
(BASE/'five-helper.json').write_text(json.dumps(dict(path=fair.__file__,sha256=fair.sha(fair.__file__),data_checkout=str(DATA),reason='Reuse the existing physical data checkout and its validated LC_RPATH/core-relative plugin collector; freeze the actual helper in each session.',inputs=len(datasets),families=20),indent=2)+'\n')
for variant,path in paths.items():
    folder=BASE/'five'/variant;folder.mkdir(parents=True,exist_ok=False)
    command=[sys.executable,str(DATA/'benchmarks/generax/fair_compare.py'),'--aioi',path,'--generax',str(DATA/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax'),'--suite',str(BASE/'five-suite.json'),'--directory',str(folder),'--cache',str(BASE/'five-cache'),'--no-import']
    with (folder/'runner.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    (folder/'command.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode),indent=2)+'\n')
    print(variant,'five-method',r.returncode,flush=True);r.check_returncode()
