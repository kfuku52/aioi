#!/usr/bin/env python3
"""Build comparable candidate-generation kernels against an immutable Release core."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
assert os.environ.get("AIOI_ROUND2_LOCK_HELD")=="1", "Use benchmarks/performance_round2_20261023/run_serial.py"
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--candidate-build',type=Path);o=p.parse_args();o.directory.mkdir(parents=True,exist_ok=False)
commands=[]
if o.candidate_build:
 cache=(o.candidate_build/'CMakeCache.txt').read_text().splitlines()
 candidate_source=Path(next(line.split('=',1)[1] for line in cache if line.startswith('CMAKE_HOME_DIRECTORY:')))
 for header in (o.source/'include').rglob('*'):
  if header.is_file():assert header.read_bytes()==(candidate_source/header.relative_to(o.source)).read_bytes(),'Candidate header ABI differs'

def run(argv,**kwargs):commands.append(argv);subprocess.run(argv,check=True,**kwargs)
flags=['/usr/bin/c++','-O3','-DNDEBUG','-std=gnu++20','-arch','arm64','-I'+str(o.source/'include')]
run(flags+['-c',str(HERE/'kernel.cpp'),'-o',str(o.directory/'kernel.o')])
def link(number,objects,build):run(flags+[str(o.directory/'kernel.o'),*map(str,objects),str(build/'libaioi_core.a'),str(build/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(build/'lib'),'-o',str(o.directory/f'kernel{number:02}')])
link(0,[],o.build)
for number in [1,2,3,4,6,8,9]:
 variant=o.directory/f'variant{number:02}';(variant/'src/search').mkdir(parents=True)
 name='nni_candidates.cpp' if number==3 else 'root_candidates.cpp' if number==8 else 'spr_candidates.cpp'
 shutil.copy2(o.source/'src/search'/name,variant/'src/search'/name)
 run(['/usr/bin/patch','-p1','-i',str(HERE/'proposals'/f'{number:02}.patch')],cwd=variant)
 obj=variant/'candidate.o';run(flags+['-c',str(variant/'src/search'/name),'-o',str(obj)]);link(number,[obj],o.build)
if o.candidate_build:link(99,[],o.candidate_build)
(o.directory/'build-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
