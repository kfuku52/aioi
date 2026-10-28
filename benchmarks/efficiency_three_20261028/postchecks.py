"""Independent references and sanitizer checks, without changing measured builds."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
DATA=Path('/opt/benchmark/user/repos/aioi');BASE=DATA/'benchmarks/results/efficiency-three-20261028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=BASE/'postchecks';OUT.mkdir(exist_ok=False);receipts=[]
env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
def run(name,command,sanitize=False):
    command=list(map(str,command));started=time.monotonic();environment=dict(env)
    if sanitize:environment.update(ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
    with (OUT/(name+'.log')).open('w') as log:r=subprocess.run(command,env=environment,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(name=name,command=command,exit_code=r.returncode,wall_seconds=time.monotonic()-started));(OUT/'commands.json').write_text(json.dumps(receipts,indent=2)+'\n')
    print(name,r.returncode,flush=True);r.check_returncode()
for variant in ['stream','means','adaptive']:
    source='adaptive-v2-source' if variant=='adaptive' else 'experimental-source'
    run('references-'+variant,[sys.executable,HERE/'build.py',variant,'--reference-only','--epoch','refs','--source',source])
run('sanitize-combined',[sys.executable,HERE/'build.py','combined','--sanitize','--epoch','v3','--source','adaptive-v2-source'])
original=(ROOT/'tests/unit/streaming_allocation_tests.cpp').read_text()
fault=original.replace('#include "aioi/likelihood.hpp"','#include "aioi/likelihood.hpp"\n#include "aioi/memory.hpp"\n#include <limits>')
fault=fault.replace('"((a:.1,b:.2):.3,(c:.4,d:.5):.6);"','"(((a:.1,b:.2):.3,(c:.4,d:.5):.6):.1,((e:.1,f:.2):.3,(g:.4,h:.5):.6):.2);"')
fault=fault.replace('{"a","b","c","d"}','{"a","b","c","d","e","f","g","h"}')
anchor='    std::size_t recovered=0,propagated=0,controls=0;'
assert fault.count(anchor)==1
fault=fault.replace(anchor,'    aioi::MemoryPlan plan;plan.limit=std::numeric_limits<std::size_t>::max();plan.block_patterns=2;plan.stream_cache=16*1024*1024;\n    aioi::MemoryBudget memory(plan);\n'+anchor)
(OUT/'stream_faults.cpp').write_text(fault)
for name,build in [('release-stream',BASE/'build-/stream'),('safe-combined',BASE/'sanitize-v3/combined')]:
    safe=name.startswith('safe');cache=(build/'CMakeCache.txt').read_text()
    def setting(k):return re.search(r'^'+k+r':[^=]*=(.*)$',cache,re.M)[1]
    source=Path(setting('CMAKE_HOME_DIRECTORY'))
    for probe,file in [('faults',OUT/'stream_faults.cpp'),('stream',HERE/'stream_probe.cpp'),('memory-fixed',ROOT/'tests/unit/memory_budget_tests.cpp'),('adaptive',HERE/'adaptive_probe.cpp')]:
        if probe=='adaptive' and not safe:continue
        target=OUT/(name+'-'+probe)
        flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if safe else ['-O3','-DNDEBUG']
        definitions=['-DAIOI_EXP_STREAM=1','-DAIOI_EXP_MEANS='+str(int(safe)),'-DAIOI_EXP_ADAPTIVE='+str(int(safe))]
        command=[setting('CMAKE_CXX_COMPILER'),'-std=c++20',*flags,*definitions,'-isysroot',setting('CMAKE_OSX_SYSROOT'),'-I'+str(source/'include'),file,build/'libaioi_core.a',build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib'),'-o',target]
        run(name+'-'+probe+'-compile',command,safe)
        args=['64','1024','128','24','1'] if probe=='stream' else []
        run(name+'-'+probe,[target,*args],safe)
(OUT/'summary.json').write_text(json.dumps(dict(passed=True,commands=len(receipts),sanitizer='ASan+UBSan, local macOS LSan disabled',measured_builds_unchanged=True),indent=2)+'\n')
