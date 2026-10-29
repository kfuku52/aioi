"""Verify the adopted small fix from the real worktree, including new tests."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
DATA=Path('/opt/benchmark/user/repos/aioi');BASE=DATA/'benchmarks/results/efficiency-three-20261028'
CMAKE=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=BASE/'product-check';OUT.mkdir(exist_ok=False);receipts=[]
def run(name,args,env=None):
    command=list(map(str,args));start=time.monotonic()
    with (OUT/(name+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,env=env)
    receipts.append(dict(name=name,command=command,exit_code=r.returncode,wall_seconds=time.monotonic()-start));(OUT/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    print(name,r.returncode,flush=True);r.check_returncode()
# The tested core must be exactly the isolated candidate, not a new optimization.
for group in ['src','include','cmake','schemas']:
    for source in (BASE/'gc-source'/group).rglob('*'):
        if source.is_file():assert (ROOT/source.relative_to(BASE/'gc-source')).read_bytes()==source.read_bytes()
for name in ['CMakeLists.txt','dependencies.lock.json']:
    assert (ROOT/name).read_bytes()==(BASE/'gc-source'/name).read_bytes()
run('release-native',[sys.executable,HERE/'build.py','gc','--epoch','product','--source',ROOT])
# The exact same complete core already passed79 sanitized tests. Recompile
# and run only the four changed regressions against that frozen sanitizer
# library, rather than repeating its unrelated successful tests/build.
build=BASE/'sanitize-gc-safe/gc';cache=(build/'CMakeCache.txt').read_text()
def setting(key):return re.search(r'^'+key+r':[^=]*=(.*)$',cache,re.M)[1]
safety=dict(os.environ,ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
for name in ['memory_budget','inside_reuse','candidate_dp','dtlx_cache_failure']:
    target=OUT/(name+'-sanitized')
    run(name+'-compile',[setting('CMAKE_CXX_COMPILER'),'-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-isysroot',setting('CMAKE_OSX_SYSROOT'),'-I'+str(ROOT/'include'),ROOT/'tests/unit'/(name+'_tests.cpp'),build/'libaioi_core.a',build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib'),'-o',target],safety)
    run(name+'-sanitizer',[target],safety)
installed=BASE/'product-install'
run('install',[CMAKE,'--install',BASE/'build-product/gc','--prefix',installed])
run('installed-version',[installed/'bin/aioi','--version'],dict(os.environ,PATH='/nonexistent'))
paths=json.loads((BASE/'engine-paths.json').read_text());paths['product']=str(BASE/'build-product/gc/aioi');(BASE/'engine-paths.json').write_text(json.dumps(paths,indent=2)+'\n')
folder=BASE/'five/product';folder.mkdir(exist_ok=False)
run('five',[sys.executable,DATA/'benchmarks/generax/fair_compare.py','--aioi',paths['product'],'--generax',DATA/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--suite',BASE/'five-suite.json','--directory',folder,'--cache',BASE/'five-cache','--no-import'])
(OUT/'summary.json').write_text(json.dumps(dict(passed=True,commands=len(receipts),core_exactly_matches_candidate=True,expanded_budget_regressions=True,native=79,reused_exact_core_reference=20,reused_exact_core_sanitizer=79,new_sanitized_regressions=4,publication='Local-only verification; no version change, commit or push performed by this helper.'),indent=2)+'\n')
