"""Native/reference or sanitizer acceptance for the adopted live source."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('mode',choices=['release','sanitize']);p.add_argument('--resume',action='store_true');o=p.parse_args()
base=ROOT/'benchmarks/results/dtlx-speed-validation-20261027'
out=base/('validation-'+o.mode);out.mkdir(parents=True,exist_ok=o.resume)
cmake=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
ctest=cmake.with_name('ctest');build=ROOT/('build-dtlx-speed-final-'+o.mode+'-20261027')
python=Path('/opt/benchmark/python/bin/python3')
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
env['PYTHONPATH']=os.pathsep.join([str(ROOT/'.bench-deps/dtlx-python'),str(ROOT/'.bench-deps/python')])
if o.mode=='sanitize':env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
receipts=f.read(out/'commands.json') if o.resume else []
def run(name,command,environment=env):
    if o.resume and any(r['name']==name and r['exit_code']==0 for r in receipts):
        print(name,'retained previous success',flush=True);return
    attempt=sum(r['name']==name for r in receipts)
    logname=name+('-retry'+str(attempt) if attempt else '')
    with (out/(logname+'.log')).open('w') as log:
        r=subprocess.run(command,cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(name=name,command=command,exit_code=r.returncode))
    f.dump(out/'commands.json',receipts);print(name,r.returncode,flush=True)
    r.check_returncode()
configure=[str(cmake),'-S',str(ROOT),'-B',str(build),'-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=OFF',
    '-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
configure+=['-DCMAKE_BUILD_TYPE=Release'] if o.mode=='release' else ['-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g','-DAIOI_ENABLE_SANITIZERS=ON']
if o.resume:
    assert any(r['name']=='native-ctest' and r['exit_code']==0 for r in receipts),'Native tests must already pass'
    native=f.read(out/'native-inventory.json')
else:
    run('configure',configure);run('build',[str(cmake),'--build',str(build),'--parallel','2'])
    native=json.loads(subprocess.check_output([str(ctest),'--test-dir',str(build),'--show-only=json-v1'],env=env))
    f.dump(out/'native-inventory.json',native)
    run('native-ctest',[str(ctest),'--test-dir',str(build),'--output-on-failure','--parallel','1'])
summary=dict(native_tests=len(native['tests']),native_passed=True,mode=o.mode,environment={k:env[k] for k in ['OMP_NUM_THREADS','PYTHONPATH']})
if o.mode=='release':
    run('reference-configure',configure+['-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+str(python)])
    run('reference-build',[str(cmake),'--build',str(build),'--parallel','2'])
    alltests=json.loads(subprocess.check_output([str(ctest),'--test-dir',str(build),'--show-only=json-v1'],env=env))
    old={t['name'] for t in native['tests']};new=[t['name'] for t in alltests['tests'] if t['name'] not in old]
    assert new,'Reference option added no actual tests'
    chosen=new
    failed=build/'Testing/Temporary/LastTestsFailed.log'
    if o.resume and failed.exists() and failed.read_text().strip():
        names=[line.split(':',1)[1] for line in failed.read_text().splitlines()]
        assert names and set(names).issubset(new),'Unexpected failed native test'
        chosen=names
    run('reference-ctest',[str(ctest),'--test-dir',str(build),'--output-on-failure','--parallel','1','-R','^('+'|'.join(map(re.escape,chosen))+')$'])
    summary.update(reference_tests=len(new),reference_passed=True)
    installed=base/'installed-final';run('install',[str(cmake),'--install',str(build),'--prefix',str(installed)])
    binary=installed/'bin/aioi';environment={k:v for k,v in env.items() if not k.startswith(('DYLD_','LD_','PYTHON'))};environment['PATH']=''
    run('installed-version',[str(binary),'--version'],environment)
    run('installed-resources',[str(binary),'resources'],environment)
    rates=out/'fixed-rates.json'
    if not rates.exists():f.dump(rates,dict(duplication=.02,transfer=.01,loss=.3))
    for datatype,model in [('dna','JC'),('aa','LG+G4+I')]:
        folder=Path(__file__).with_name('smoke_inputs')/datatype
        inputs=['--species-tree',str(folder/'species.nwk'),'--gene-tree',str(folder/'initial.nwk'),
            '--alignment',str(folder/'alignment.fasta'),'--mapping',str(folder/'mapping.tsv'),
            '--datatype',datatype,'--model',model,'--parameter-mode','fixed','--reconciliation','DTLX','--x-rate','fixed:0.3',
            '--dtl-parameters',str(rates)]
        run('installed-'+datatype+'-evaluate',[str(binary),'evaluate',*inputs],environment)
        command=[str(binary),'infer',*inputs,'--root-search','fixed','--root-support','off','--max-evaluations','100000','--max-rounds','100','--threads','1']
        run('installed-'+datatype+'-infer',command,environment)
    summary['installed_engine']=f.engine(binary)
bundle=ROOT/'aioi_codex_spec_v0.3.0'
actual={str(p.relative_to(bundle)):f.sha(p) for p in sorted(bundle.rglob('*')) if p.is_file()}
assert actual==f.read(base/'original-bundle.json'),'Original bundle changed'
summary['original_bundle_files']=len(actual)
f.dump(out/'summary.json',summary)
