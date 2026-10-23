#!/usr/bin/env python3
"""Link the actual frozen CLI with each verified full likelihood TU."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/04_transition_storage'
BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build'
main=BASE/'CMakeFiles/aioi.dir/src/cli/main.cpp.o'
prefix=['/Library/Developer/CommandLineTools/usr/bin/c++','-O3','-DNDEBUG','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-Wl,-search_paths_first','-Wl,-headerpad_max_install_names']
commands=[]
paths=[main,BASE/'libaioi_core.a',BASE/'lib/libhmsbeagle.1.dylib']
for variant in ['baseline','candidate']:
    obj=OUT/'build'/('baseline-likelihood.o' if variant=='baseline' else 'likelihood.o')
    binary=OUT/(variant+'-aioi')
    command=list(map(str,prefix+[main,obj,BASE/'libaioi_core.a',BASE/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(BASE/'lib'),'-o',binary]))
    p=subprocess.run(command,text=True,capture_output=True)
    (OUT/f'{variant}-cli-build.stdout').write_text(p.stdout)
    (OUT/f'{variant}-cli-build.stderr').write_text(p.stderr)
    commands.append(dict(variant=variant,command=command,exit_code=p.returncode))
    (OUT/'cli-build-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(variant,p.returncode,flush=True)
    p.check_returncode()
    paths += [obj,binary]
(OUT/'cli-binary-manifest.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')
