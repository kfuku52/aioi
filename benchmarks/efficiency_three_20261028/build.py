"""Build and check identical CMake configurations in the shared serial lock."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
DATA=Path('/opt/benchmark/user/repos/aioi')
OUT=DATA/'benchmarks/results/efficiency-three-20261028'
CMAKE=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
CTEST=CMAKE.with_name('ctest')
PYTHON=Path('/opt/benchmark/python/bin/python3')
p=argparse.ArgumentParser();p.add_argument('variants',nargs='*',default=['baseline','stream','means','adaptive']);p.add_argument('--sanitize',action='store_true');p.add_argument('--references',action='store_true');p.add_argument('--reference-only',action='store_true');p.add_argument('--epoch',default='');p.add_argument('--source');o=p.parse_args()
if o.reference_only:o.references=True
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
if o.sanitize:env.update(ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
for variant in o.variants:
    assert variant in ['baseline','stream','means','adaptive','combined','gc']
    source=OUT/(o.source or ('baseline-source' if variant=='baseline' else 'experimental-source'))
    build=OUT/(('sanitize-' if o.sanitize else 'build-')+o.epoch)/variant
    record=OUT/(('sanitize-records' if o.sanitize else 'build-records')+o.epoch)/variant
    record.mkdir(parents=True,exist_ok=True)
    flags=[]
    if variant!='baseline':
        flags=['-DCMAKE_CXX_FLAGS='+' '.join('-DAIOI_EXP_'+name.upper()+'='+str(int(variant in [name,'combined'])) for name in ['stream','means','adaptive'])]
    configure=[CMAKE,'-S',source,'-B',build,'-DCMAKE_BUILD_TYPE='+('Debug' if o.sanitize else 'Release'),'-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS='+('ON' if o.references else 'OFF'),'-DPython3_EXECUTABLE='+str(PYTHON),'-DAIOI_BEAGLE_SOURCE_DIR='+str(DATA/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'),*flags]
    if o.sanitize:configure+=['-DAIOI_ENABLE_SANITIZERS=ON','-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g']
    check=[CTEST,'--test-dir',build,'--output-on-failure','--parallel','2']
    if o.reference_only:check+=['-R','reference']
    commands=[('configure',configure),('build',[CMAKE,'--build',build,'--parallel','2']),('ctest',check)]
    receipts=[]
    for name,command in commands:
        command=list(map(str,command));started=time.monotonic()
        with (record/(name+'.log')).open('w') as log:
            result=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT)
        receipts.append(dict(name=name,command=command,exit_code=result.returncode,wall_seconds=time.monotonic()-started))
        (record/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
        print(variant,name,result.returncode,flush=True)
        result.check_returncode()
    files=[source/'CMakeLists.txt',source/'dependencies.lock.json']
    for folder in ['src','include','cmake','tests','schemas']:
        files.extend(x for x in (source/folder).rglob('*') if x.is_file())
    (record/'source.json').write_text(json.dumps({str(x.relative_to(source)):hashlib.sha256(x.read_bytes()).hexdigest() for x in files},indent=2)+'\n')
    (record/'inventory.json').write_bytes(subprocess.check_output([str(CTEST),'--test-dir',str(build),'--show-only=json-v1'],env=env))
