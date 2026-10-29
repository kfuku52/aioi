"""CMake baseline and exact-flag native overlays for isolated trials."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/recurrence-fastpaths-20261027'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
BASE=ROOT/'build-recurrence-baseline-20261027'
p=argparse.ArgumentParser();p.add_argument('variant');p.add_argument('--drivers-only',action='store_true');o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
source=OUT/(o.variant+'-source');dest=OUT/'engines'/o.variant;dest.mkdir(parents=True,exist_ok=o.drivers_only)
commands=[];receipts=json.loads((dest/'commands.json').read_text()) if o.drivers_only else []
def run(command,cwd=ROOT):
    i=len(receipts)
    with (dest/f'{i}.log').open('w') as log:r=subprocess.run(command,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,cwd=str(cwd),exit_code=r.returncode))
    (dest/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    if r.returncode:raise SystemExit(r.returncode)

if o.drivers_only:pass
elif o.variant=='baseline':
    run([str(CMAKE),'-S',str(source),'-B',str(BASE),'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON',
        '-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BUILD_BENCHMARKS=ON','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
        '-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')])
    run([str(CMAKE),'--build',str(BASE),'--parallel','2','--target','aioi'])
    shutil.copy2(BASE/'libaioi_core.a',dest/'libaioi_core.a');shutil.copy2(BASE/'aioi',dest/'aioi')
else:
    shutil.copy2(OUT/'engines/baseline/libaioi_core.a',dest/'libaioi_core.a')
    entries=json.loads((BASE/'compile_commands.json').read_text())
    changed=['src/reconciliation/undated.cpp']
    if o.variant in ['c','ci','abcd','ci2','abcd2','ci3','abcd3']:changed+=['src/numerics/tree_transfer_solve.cpp']
    objects=[]
    for name in changed:
        entry=next(e for e in entries if e['file'].endswith('/'+name))
        args=shlex.split(entry['command']);obj=dest/(Path(name).name+'.o')
        args=[a.replace(str(OUT/'baseline-source'),str(source)) for a in args]
        args[args.index('-o')+1]=str(obj)
        run(args,Path(entry['directory']));objects.append(str(obj))
    run(['/usr/bin/ar','-r',str(dest/'libaioi_core.a'),*objects])
    link=shlex.split((BASE/'CMakeFiles/aioi.dir/link.txt').read_text())
    link=[str(dest/'libaioi_core.a') if a=='libaioi_core.a' else a for a in link]
    link[link.index('-o')+1]=str(dest/'aioi');run(link,BASE)

compiler=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64',
    '-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I',str(source/'include')]
libs=[str(dest/'libaioi_core.a'),'-L',str(BASE/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(BASE/'lib'),'-ldl','-pthread']
for name in ['driver','verify']:
    run(compiler+[str(Path(__file__).with_name(name+'.cpp'))]+libs+['-o',str(dest/name)])
if o.variant in ['baseline','c']:
    run(compiler+(['-DAIOI_BATCH_SOLVER'] if o.variant=='c' else [])+
        [str(Path(__file__).with_name('batch_driver.cpp'))]+libs+['-o',str(dest/'batch_driver')])
print(dest,flush=True)
