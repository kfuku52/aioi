"""Configure/build one frozen source; run through the shared serial lock."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/dtlx-speed-validation-20261027'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
p=argparse.ArgumentParser()
p.add_argument('variant')
p.add_argument('--source',type=Path)
p.add_argument('--all',action='store_true')
o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
source=o.source or OUT/('baseline-source' if o.variant=='baseline' else 'candidate-source')
build=ROOT/('build-dtlx-speed-'+o.variant+'-20261027')
dest=OUT/'builds'/o.variant;dest.mkdir(parents=True,exist_ok=True)
commands=[
    [str(CMAKE),'-S',str(source),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON',
     '-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BUILD_BENCHMARKS=ON',
     '-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')],
    [str(CMAKE),'--build',str(build),'--parallel','2']+([] if o.all else ['--target','aioi','aioi_candidate_dp_benchmark']),
    ['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64','-isysroot',
     '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I',str(source/'include'),
     str(Path(__file__).with_name('driver.cpp')),str(build/'libaioi_core.a'),'-L',str(build/'lib'),
     '-lhmsbeagle','-Wl,-rpath,'+str(build/'lib'),'-ldl','-pthread','-o',str(build/'dtlx_speed_driver')]
]
receipts=[]
for i,command in enumerate(commands):
    with (dest/f'{i}.log').open('w') as log:
        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=result.returncode))
    (dest/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    if result.returncode: raise SystemExit(result.returncode)
print(build,flush=True)
