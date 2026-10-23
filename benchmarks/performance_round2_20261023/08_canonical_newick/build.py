#!/usr/bin/env python3
"""Use exact CMake compile/link flags and replace one archive object only."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py.'
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
BASE=OUT.parent/'baseline-build'
FROZEN=OUT.parent/'baseline-source'
parser=argparse.ArgumentParser();parser.add_argument('--sanitizers',action='store_true');args=parser.parse_args()
build=OUT/('sanitizer-build' if args.sanitizers else 'build');build.mkdir(parents=True,exist_ok=True)
commands=[]
def run(command,cwd=ROOT):
    p=subprocess.run(command,cwd=cwd,text=True,capture_output=True)
    commands.append(dict(command=command,cwd=str(cwd),exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
    (build/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if p.returncode:raise SystemExit(p.stderr or p.stdout)
    return p.stdout
run(['python3',str(HERE/'prepare.py')])
archive=BASE/'libaioi_core.a'
if not archive.exists():raise SystemExit('Frozen baseline library not ready; rerun after baseline build.')
flags_text=(BASE/'CMakeFiles/aioi_core.dir/flags.make').read_text()
flags=[]
for key in ['CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS']:
    flags+=shlex.split(re.search(r'^'+key+r' = (.*)$',flags_text,re.M).group(1))
extra=['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-g'] if args.sanitizers else []
compiler='/usr/bin/clang++'
run([compiler]+flags+extra+['-c',str(OUT/'source/src/sequence/likelihood.cpp'),'-o',str(build/'likelihood.cpp.o')])
candidate_archive=build/'libaioi_core.a';shutil.copy2(archive,candidate_archive)
members=run(['/usr/bin/ar','t',str(candidate_archive)]).splitlines()
if members.count('likelihood.cpp.o')!=1:raise SystemExit('Expected exactly one likelihood.cpp.o archive member.')
run(['/usr/bin/ar','r',str(candidate_archive),str(build/'likelihood.cpp.o')])
link=shlex.split((BASE/'CMakeFiles/aioi.dir/link.txt').read_text())
link_output=link.index('-o')+1
main_objects=[arg for arg in link if arg.endswith('.o')]
tail=[arg for arg in link[link_output+1:] if arg not in main_objects]
if 'libaioi_core.a' not in tail:raise SystemExit('Unexpected baseline aioi link command.')
for name,lib in [('baseline',archive),('candidate',candidate_archive)]:
    if args.sanitizers and name=='baseline':continue
    dependencies=[str(lib) if arg=='libaioi_core.a' else arg for arg in tail]
    run([compiler]+flags+extra+[str(HERE/'driver.cpp'),str(OUT/'frozen_reference.cpp'),'-o',str(build/name)]+dependencies,cwd=BASE)
if not args.sanitizers:
    cli=link[:];cli[link_output]=str(build/'aioi');cli=[str(candidate_archive) if arg=='libaioi_core.a' else arg for arg in cli]
    run(cli,cwd=BASE)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=[HERE/'driver.cpp',HERE/'prepare.py',HERE/'build.py',HERE/'measure.py',OUT/'frozen_reference.cpp',OUT/'source/src/sequence/likelihood.cpp',archive,candidate_archive,build/'likelihood.cpp.o',build/'candidate']
if not args.sanitizers:paths += [build/'baseline',build/'aioi',BASE/'aioi']
(build/'manifest.json').write_text(json.dumps({'compiler':run([compiler,'--version']),'cmake_flags':flags_text,
 'sanitizer_scope':'complete canonical translation unit, frozen oracle and driver; other baseline archive objects uninstrumented' if args.sanitizers else None,
 'commands':commands,'hashes':{str(p.relative_to(ROOT)):sha(p) for p in paths}},indent=2)+'\n')
print('Built '+str(build))
