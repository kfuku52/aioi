#!/usr/bin/env python3
"""Build the candidate and compile the identical probe against both libraries."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
SHARED=Path('/opt/benchmark/user/repos/aioi')
CMAKE=SHARED/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
def main():
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    commands=[
        [CMAKE,'-S',ROOT,'-B',OUT/'after','-DCMAKE_BUILD_TYPE=Release',
         '-DBUILD_TESTING=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF',
         '-DAIOI_BEAGLE_SOURCE_DIR='+str(SHARED/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')],
        [CMAKE,'--build',OUT/'after','--parallel','2'],
        [CMAKE.with_name('ctest'),'--test-dir',OUT/'after','--output-on-failure','--parallel','2'],
    ]
    for variant in ('before','after'):
        build=OUT/variant
        commands.append(['c++','-std=c++20','-O3','-DNDEBUG','-I'+str(ROOT/'include'),
                         ROOT/'benchmarks/ram_20261025/probe.cpp',build/'libaioi_core.a',
                         build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib'),'-o',build/'ram_probe_v2'])
    if '--probes-only' in sys.argv:commands=commands[3:]
    receipt=[]
    for i,command in enumerate(commands):
        print('candidate build/check',i,flush=True);start=time.monotonic()
        with (OUT/f'build-{i}.log').open('w') as log:
            result=subprocess.run(list(map(str,command)),stdout=log,stderr=subprocess.STDOUT)
        receipt.append(dict(command=list(map(str,command)),exit_code=result.returncode,wall_seconds=time.monotonic()-start))
        (OUT/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
        if result.returncode:raise SystemExit(result.returncode)
if __name__=='__main__':main()
