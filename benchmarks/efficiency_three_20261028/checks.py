"""Exercise adaptive quota ownership, explicit caps and nested scopes."""
import json
import os
import re
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=BASE/'adaptive-checks-v2';OUT.mkdir(exist_ok=False)
build=BASE/'build-v2/adaptive';cache=(build/'CMakeCache.txt').read_text()
def setting(name):return re.search(r'^'+name+r':[^=]*=(.*)$',cache,re.M)[1]
source=Path(setting('CMAKE_HOME_DIRECTORY'))
command=[setting('CMAKE_CXX_COMPILER'),'-std=c++20','-O3','-DNDEBUG','-DAIOI_EXP_ADAPTIVE=1','-isysroot',setting('CMAKE_OSX_SYSROOT'),'-I'+str(source/'include'),str(Path(__file__).with_name('adaptive_probe.cpp')),str(build/'libaioi_core.a'),str(build/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(build/'lib'),'-o',str(OUT/'probe')]
with (OUT/'compile.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
(OUT/'compile.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode),indent=2)+'\n');r.check_returncode()
r=subprocess.run([str(OUT/'probe')],text=True,capture_output=True)
(OUT/'stdout.json').write_text(r.stdout);(OUT/'stderr.log').write_text(r.stderr);r.check_returncode()
print(r.stdout,flush=True)
