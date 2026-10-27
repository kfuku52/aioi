"""Run the repository native CTest entrypoint on the isolated prototype."""
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/recipient-means-cache-20261027/checks'
OUT.mkdir(parents=True,exist_ok=False)
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
commands=[
    ['python3',str(Path(__file__).with_name('build.py')),'candidate','--all'],
    [str(CMAKE.with_name('ctest')),'--test-dir',str(ROOT/'build-recipient-means-candidate-20261027'),
        '--output-on-failure','--parallel','2']]
receipts=[]
for i,command in enumerate(commands):
    with (OUT/f'{i}.log').open('w') as log:
        r=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=r.returncode))
    (OUT/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    if r.returncode:raise SystemExit(r.returncode)
print('Native CTest passed',flush=True)
