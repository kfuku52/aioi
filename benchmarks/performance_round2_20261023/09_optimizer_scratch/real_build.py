#!/usr/bin/env python3
"""Link exact baseline core, overlaying only the complete candidate optimize object."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BASE=OUT.parent/'baseline-build';FROZEN=OUT.parent/'baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
BUILD=OUT/'build';commands=[]
settings={}
for line in (BASE/'CMakeFiles/aioi_core.dir/flags.make').read_text().splitlines():
    if ' = ' in line:
        k,v=line.split(' = ',1);settings[k]=shlex.split(v)
compiler='/Library/Developer/CommandLineTools/usr/bin/c++';common=[compiler]+settings['CXX_DEFINES']+settings['CXX_INCLUDES']+settings['CXX_FLAGS']
def run(cmd):
    start=time.perf_counter();r=subprocess.run(cmd,text=True,capture_output=True);row=dict(command=cmd,exit_code=r.returncode,wall_seconds=time.perf_counter()-start,stdout=r.stdout,stderr=r.stderr);commands.append(row)
    (OUT/'real-build-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode: raise SystemExit(r.stderr)
link=[str(BASE/'libaioi_core.a'),str(BASE/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(BASE/'lib')]
for variant in ['baseline','candidate']:
    overlay=[str(BUILD/'candidate.o')] if variant=='candidate' else []
    run(common+[str(HERE/'real_model.cpp')]+overlay+link+['-o',str(BUILD/('real-'+variant))])
# Reuse the exact CMake CLI link command, adjusting only output and adding the
# candidate object before the static core archive so no other object changes.
cmd=shlex.split((BASE/'CMakeFiles/aioi.dir/link.txt').read_text());cmd[cmd.index('-o')+1]=str(OUT/'aioi')
for i,arg in enumerate(cmd):
    if arg=='libaioi_core.a': cmd[i:i]=[str(BUILD/'candidate.o')];break
cmd=[str(BASE/x) if x.startswith('CMakeFiles/') or x in ['libaioi_core.a','lib/libhmsbeagle.1.dylib'] else x for x in cmd]
run(cmd)
for name in ['model','rate_reuse','reconciliation_gradient']:
    run(common+[str(FROZEN/('tests/unit/'+name+'_tests.cpp')),str(BUILD/'candidate.o')]+link+['-o',str(BUILD/(name+'-tests'))])
    run([str(BUILD/(name+'-tests'))])
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [BASE/'libaioi_core.a',BASE/'aioi',BASE/'CMakeFiles/aioi_core.dir/flags.make',BASE/'CMakeFiles/aioi.dir/link.txt',BUILD/'candidate.o',BUILD/'real-baseline',BUILD/'real-candidate',OUT/'aioi',HERE/'real_model.cpp',HERE/'real_build.py']}
(OUT/'real-build-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(status='built_and_native_tests_passed',candidate_cli=str(OUT/'aioi'))))
