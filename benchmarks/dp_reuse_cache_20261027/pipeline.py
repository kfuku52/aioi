"""Serialized build/correctness/first whole-inference experiment."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
from study import ROOT,HERE,OUT,CMAKE,f,overlay

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
dest=OUT/'correctness';dest.mkdir(parents=True,exist_ok=False)
receipts=[]
def run(name,cmd,cwd=ROOT):
    with (dest/(name+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(name=name,command=cmd,exit_code=r.returncode));f.dump(dest/'commands.json',receipts)
    print(name,r.returncode,flush=True);r.check_returncode()

build=ROOT/'build-dp-reuse-cache-baseline-20261027'
run('baseline-native',[str(CMAKE.with_name('ctest')),'--test-dir',str(build),'--output-on-failure','--parallel','1'])
for variant in ['eta','rate','combined']:
    overlay(variant)
    out=OUT/'engines'/variant
    names=['model','rate_reuse','inside_reuse','directional_root','candidate_dp','search_deadline','dtlx_cache_failure']
    for name in names:
        target='aioi_'+name+'_tests'
        cmd=shlex.split((build/('CMakeFiles/'+target+'.dir/link.txt')).read_text())
        cmd[cmd.index('-o')+1]=str(out/target)
        cmd=[str(out/'libaioi_core.a') if x=='libaioi_core.a' else x for x in cmd]
        run(variant+'-link-'+name,cmd,cwd=build)
        run(variant+'-'+name,[str(out/target)])
    if variant in ['eta','combined']:
        cmd=shlex.split((build/'CMakeFiles/aioi_model_tests.dir/link.txt').read_text())
        cmd[cmd.index('-o')+1]=str(out/'eta_memo_tests')
        cmd=[str(out/'libaioi_core.a') if x=='libaioi_core.a' else x for x in cmd]
        cmd=[str(HERE/'eta_memo_tests.cpp') if x.endswith('model_tests.cpp.o') else x for x in cmd]
        cmd[1:1]=['-std=c++20','-I',str(OUT/(variant+'-source')/'include')]
        run(variant+'-compile-memo',cmd,cwd=build);run(variant+'-memo',[str(out/'eta_memo_tests')])
f.dump(dest/'summary.json',dict(passed=True,commands=len(receipts)))
run('screen',[sys.executable,str(HERE/'run.py'),'--directory',str(OUT/'screen')])
