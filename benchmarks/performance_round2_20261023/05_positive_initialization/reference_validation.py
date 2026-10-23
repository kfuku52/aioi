#!/usr/bin/env python3
"""Validate complete native and consistently sanitized public reference models."""
from pathlib import Path
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py without nested locking.'
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build'
FROZEN=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
TARGET=OUT/'reference-validation';TARGET.mkdir(exist_ok=True)
assert not (TARGET/'commands.json').exists(), 'Retain prior reference validation rather than overwriting.'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
commands=[]
def run(label,command):
    command=list(map(str,command));start=time.perf_counter();result=subprocess.run(command,text=True,capture_output=True)
    (TARGET/(label+'.stdout')).write_text(result.stdout);(TARGET/(label+'.stderr')).write_text(result.stderr)
    commands.append({'label':label,'command':command,'returncode':result.returncode,'wall_s':time.perf_counter()-start,'stdout_sha256':sha(TARGET/(label+'.stdout')),'stderr_sha256':sha(TARGET/(label+'.stderr'))})
    (TARGET/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');print(json.dumps(commands[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
    return result.stdout

def flags(build):
    text=(build/'CMakeFiles/aioi_core.dir/flags.make').read_text()
    compiler=re.search(r'^# compile CXX with (.+)$',text,re.M)[1]
    return [compiler,*shlex.split(re.search(r'^CXX_FLAGS = (.*)$',text,re.M)[1]),*shlex.split(re.search(r'^CXX_INCLUDES = (.*)$',text,re.M)[1])]

def link(build):return [build/'libaioi_core.a',build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib')]

initial={'driver_sha256':sha(HERE/'reference_driver.cpp'),'registration_sha256':sha(ROOT/'docs/performance_round2_20261023/05_positive_initialization/confirmation-registration.md'),'baseline_core_sha256':sha(BASE/'libaioi_core.a'),'candidate_object_sha256':sha(OUT/'build/candidate.o'),'native_flags_make_sha256':sha(BASE/'CMakeFiles/aioi_core.dir/flags.make'),'script_sha256':sha(Path(__file__))}
(TARGET/'input-manifest.json').write_text(json.dumps(initial,indent=2)+'\n')
for variant in ['baseline','candidate']:
    overlay=[] if variant=='baseline' else [OUT/'build/candidate.o']
    for name,source in [('public',HERE/'reference_driver.cpp'),('original',FROZEN/'tests/unit/positive_recipients_tests.cpp')]:
        binary=TARGET/(variant+'-'+name)
        run('build-'+variant+'-'+name,flags(BASE)+[source,*overlay,*link(BASE),'-o',binary])
        run('run-'+variant+'-'+name,[binary])
for name in ['public','original']:
    assert (TARGET/('run-baseline-'+name+'.stdout')).read_bytes()==(TARGET/('run-candidate-'+name+'.stdout')).read_bytes(), 'Native scientific records differ: '+name

# All core, tree, timing and BEAGLE dependencies are built with the same sanitizer
# configuration. No uninstrumented frozen archive is linked into these binaries.
SOURCE=OUT/'source';candidate=(SOURCE/'src/reconciliation/positive_recipients.cpp').read_bytes()
shutil.copytree(FROZEN,SOURCE,dirs_exist_ok=True)
(SOURCE/'src/reconciliation/positive_recipients.cpp').write_bytes(candidate)
source_inventory={str(p.relative_to(FROZEN)):sha(p) for p in FROZEN.rglob('*') if p.is_file()}
candidate_inventory={str(p.relative_to(SOURCE)):sha(p) for p in SOURCE.rglob('*') if p.is_file()}
assert source_inventory.keys()==candidate_inventory.keys()
assert [key for key in source_inventory if source_inventory[key]!=candidate_inventory[key]]==['src/reconciliation/positive_recipients.cpp']
(TARGET/'full-source-inventory.json').write_text(json.dumps({'baseline':source_inventory,'candidate':candidate_inventory},indent=2)+'\n')
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';CTEST=CMAKE.with_name('ctest');SAN=OUT/'reference-sanitizer-build'
run('san-configure',[CMAKE,'-S',SOURCE,'-B',SAN,'-DCMAKE_BUILD_TYPE=Debug','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=OFF','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON','-DCMAKE_CXX_COMPILER=/Library/Developer/CommandLineTools/usr/bin/c++','-DCMAKE_OSX_ARCHITECTURES=arm64','-DCMAKE_OSX_SYSROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')])
run('san-build',[CMAKE,'--build',SAN,'--parallel','2','--target','aioi_positive_recipients_tests'])
run('san-original-ctest',[CTEST,'--test-dir',SAN,'-R','^positive_recipients_correctness$','--output-on-failure'])
sanflags=flags(SAN)
run('san-baseline-object',sanflags+['-c',FROZEN/'src/reconciliation/positive_recipients.cpp','-o',TARGET/'san-baseline.o'])
for variant in ['baseline','candidate']:
    overlay=[] if variant=='candidate' else [TARGET/'san-baseline.o']
    for name,source in [('public',HERE/'reference_driver.cpp'),('original',FROZEN/'tests/unit/positive_recipients_tests.cpp')]:
        binary=TARGET/('san-'+variant+'-'+name)
        run('san-build-'+variant+'-'+name,sanflags+[source,*overlay,*link(SAN),'-o',binary])
        run('san-run-'+variant+'-'+name,[binary])
for name in ['public','original']:
    assert (TARGET/('san-run-baseline-'+name+'.stdout')).read_bytes()==(TARGET/('san-run-candidate-'+name+'.stdout')).read_bytes(), 'Sanitized scientific records differ: '+name
paths=[p for p in TARGET.iterdir() if p.is_file() and p.name not in ['final-manifest.json']]
paths += [SAN/'libaioi_core.a',SAN/'lib/libhmsbeagle.1.dylib',SAN/'CMakeFiles/aioi_core.dir/flags.make']
(TARGET/'final-manifest.json').write_text(json.dumps({'status':'passed','native_public_records_equal':True,'native_original_records_equal':True,'sanitized_public_records_equal':True,'sanitized_original_records_equal':True,'hashes':{str(p.relative_to(ROOT)):sha(p) for p in paths}},indent=2)+'\n')
print(json.dumps({'status':'passed','commands':len(commands),'scope':'complete public reference score/gradient/ML, original unit, consistent full-core/BEAGLE ASan/UBSan'}))
