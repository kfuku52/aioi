#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,subprocess,time
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent;out=r/'benchmarks/results/performance-round2-20261023/01_edge_scratch';base=out.parent/'baseline-build';snap=out.parent/'baseline-source'
attempt=out/"build-attempts"/str(time.time_ns());attempt.mkdir(parents=True)
commands=[]
def run(label,cmd):
 t=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);(attempt/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(label=label,command=cmd,exit_code=p.returncode,wall_seconds=time.perf_counter()-t));(out/'build-record.json').write_text(json.dumps(commands,indent=2)+'\n');(attempt/'build-record.json').write_text(json.dumps(commands,indent=2)+'\n');print(label,p.returncode,flush=True);p.check_returncode()
flags=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-Wall','-Wextra','-Wpedantic','-Wconversion','-Wshadow','-I'+str(snap/'include'),'-I'+str(r/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
run('candidate-object',flags+['-c',str(out/'candidate-source/src/sequence/likelihood.cpp'),'-o',str(out/'candidate-likelihood.o')])
run('frozen-reference',flags+['-c',str(here/'frozen_reference.cpp'),'-o',str(out/'frozen-reference.o')])
link=[str(out/'candidate-likelihood.o'),str(base/'libaioi_core.a'),'-L'+str(base/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(base/'lib')]
run('driver-build',flags+[str(here/'driver.cpp'),str(out/'frozen-reference.o')]+link+['-o',str(out/'driver')])
run('baseline-driver-build',flags+[str(here/'driver.cpp'),str(out/'frozen-reference.o')]+link[1:]+['-o',str(out/'driver-baseline')])
run('candidate-cli-build',['/Library/Developer/CommandLineTools/usr/bin/c++','-O3','-DNDEBUG','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-Wl,-search_paths_first','-Wl,-headerpad_max_install_names',str(base/'CMakeFiles/aioi.dir/src/cli/main.cpp.o')]+link+['-o',str(out/'aioi')])
run('verification',[str(out/'driver'),'verify'])
for name in ['model','aa','sequence_branch']:
 run(name+'-build',flags+[str(snap/('tests/unit/'+name+'_tests.cpp'))]+link+['-o',str(out/(name+'-tests'))])
 run(name+'-test',[str(out/(name+'-tests'))])
files=[here/'protocol.json',here/'prepare.py',here/'candidate.patch',here/'frozen_reference.cpp',here/'driver.cpp',here/'build.py',here/'run.py',out/'candidate-source/src/sequence/likelihood.cpp',out/'candidate-likelihood.o',out/'frozen-reference.o',out/'driver',out/'driver-baseline',out/'aioi',base/'libaioi_core.a',base/'aioi',base/'CMakeFiles/aioi_core.dir/flags.make',base/'CMakeFiles/aioi.dir/link.txt',snap/'src/sequence/likelihood.cpp']
(out/'hashes.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2)+'\n')
