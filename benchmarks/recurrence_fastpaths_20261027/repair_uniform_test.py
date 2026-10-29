"""Retain the uniform RHS from the copy-test failure in scalar/batch acceptance checks."""
import os
import shutil
import subprocess
from run import ROOT,HERE,BASE,f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
source=BASE/'final-v4-source';out=BASE/'final-v4c-release';out.mkdir()
shutil.copy2(source/'tests/unit/tree_transfer_batch_tests.cpp',out/'before-uniform-case.cpp')
shutil.copy2(HERE/'batch_tests.cpp',source/'tests/unit/tree_transfer_batch_tests.cpp')
f.dump(BASE/'final-v4-source-uniform-tests.json',{str(p.relative_to(source)):f.sha(p) for p in sorted(source.rglob('*')) if p.is_file() and '__pycache__' not in p.parts})
cmake=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';build=ROOT/'build-recurrence-release-v4-20261027'
commands=[[str(cmake),'--build',str(build),'--parallel','2','--target','aioi_tree_transfer_batch_tests'],
 [str(cmake.with_name('ctest')),'--test-dir',str(build),'--output-on-failure','--parallel','2']]
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/dtlx-python')+':'+str(ROOT/'.bench-deps/python'));receipts=[]
for i,c in enumerate(commands):
    with (out/f'{i}.log').open('w') as log:r=subprocess.run(c,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=c,exit_code=r.returncode));f.dump(out/'commands.json',receipts)
    if r.returncode:raise SystemExit(r.returncode)
