"""Fresh ordinary CMake build and native/reference/sanitizer entrypoints."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from run import ROOT,HERE,BASE,f

p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','release','sanitize']);p.add_argument('--variant',default='abd');p.add_argument('--epoch',default='');o=p.parse_args()
tag='final'+('-'+o.epoch if o.epoch else '')
source=BASE/(tag+'-source')
if o.mode=='prepare':
    shutil.copytree(BASE/(o.variant+'-source'),source)
    shutil.copy2(HERE/'fastpath_tests.cpp',source/'tests/unit/recurrence_fastpath_tests.cpp')
    cmake=source/'CMakeLists.txt'
    cmake.write_text(cmake.read_text()+f'''
if(BUILD_TESTING)
    add_executable(aioi_recurrence_fastpath_tests tests/unit/recurrence_fastpath_tests.cpp)
    target_link_libraries(aioi_recurrence_fastpath_tests PRIVATE aioi_core)
    target_compile_definitions(aioi_recurrence_fastpath_tests PRIVATE AIOI_TEST_ZERO_TRANSFER={int('a' in o.variant)} AIOI_TEST_COMPLETE_EXTINCTION={int('d' in o.variant)})
    add_test(NAME recurrence_fastpath_boundaries COMMAND aioi_recurrence_fastpath_tests)
endif()
''')
    if 'c' in o.variant:
        shutil.copy2(HERE/'batch_tests.cpp',source/'tests/unit/tree_transfer_batch_tests.cpp')
        cmake.write_text(cmake.read_text()+'''
if(BUILD_TESTING)
    add_executable(aioi_tree_transfer_batch_tests tests/unit/tree_transfer_batch_tests.cpp)
    target_link_libraries(aioi_tree_transfer_batch_tests PRIVATE aioi_core)
    target_compile_definitions(aioi_tree_transfer_batch_tests PRIVATE AIOI_TEST_BATCH_OWNED=1)
    add_test(NAME tree_transfer_batch_boundaries COMMAND aioi_tree_transfer_batch_tests)
endif()
''')
    # Development-only reference scripts, copied with hashes; never product dependencies.
    shutil.copytree(ROOT/'benchmarks/generax',source/'benchmarks/generax',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT/'aioi_codex_spec_v0.3.0',source/'aioi_codex_spec_v0.3.0')
    f.dump(BASE/(tag+'-source.json'),{str(p.relative_to(source)):f.sha(p) for p in sorted(source.rglob('*')) if p.is_file()})
    f.dump(BASE/(tag+'-variant.json'),dict(variant=o.variant,prototype_only=True))
    print(source);raise SystemExit(0)
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
cmake=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
build=ROOT/('build-recurrence-'+o.mode+('-'+o.epoch if o.epoch else '')+'-20261027')
dest=BASE/(tag+'-'+o.mode);dest.mkdir(parents=True,exist_ok=False)
commands=[[str(cmake),'-S',str(source),'-B',str(build),'-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=OFF',
    '-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]]
if o.mode=='release':commands[0]+=['-DCMAKE_BUILD_TYPE=Release','-DAIOI_ENABLE_REFERENCE_TESTS=ON',
    '-DPython3_EXECUTABLE='+str(Path('/opt/benchmark/python/bin/python3'))]
else:commands[0]+=['-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON']
commands+=[[str(cmake),'--build',str(build),'--parallel','2'],
    [str(cmake.with_name('ctest')),'--test-dir',str(build),'--output-on-failure','--parallel','2']]
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/dtlx-python')+':'+str(ROOT/'.bench-deps/python'))
if o.mode=='sanitize':env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
receipts=[]
for i,command in enumerate(commands):
    with (dest/f'{i}.log').open('w') as log:r=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=r.returncode));f.dump(dest/'commands.json',receipts)
    if r.returncode:raise SystemExit(r.returncode)
print(build,flush=True)
