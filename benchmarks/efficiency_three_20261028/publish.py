"""Versioned delivery checks; never publishes a ref or changes historic runs."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2];DATA=Path('/opt/benchmark/user/repos/aioi')
STUDY=DATA/'benchmarks/results/efficiency-three-20261028'
CMAKE=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
BEAGLE=DATA/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'
VERSION='0.1.27-dev';LOCAL='27994ede'
p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=a.output.resolve();OUT.mkdir(exist_ok=False)
sys.path[:0]=[str(DATA/'benchmarks/generax'),str(DATA/'.bench-deps/dtlx-python'),str(DATA/'.bench-deps/python')]
import fair_compare as fair
import jsonschema
assert fair.sha(fair.__file__)=='fca614965f8733d22b9a743d871b1d123a4467af82d8f2e5cdb6cfa224978ccc'
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
entry=ROOT/'benchmarks/large_aa_full_20261023/delivery.py'
delivery=load_module('delivery',entry)
measure=load_module('study_measure',ROOT/'benchmarks/efficiency_three_20261028/measure.py')
verifier=load_module('standing_verifier',ROOT/'benchmarks/dtlx_speed_validation_20261027/verify_five.py')
frozen=delivery.inventory()
assert subprocess.check_output(['git','rev-parse',a.base],cwd=ROOT,text=True).strip()==a.base
assert subprocess.check_output(['git','merge-base',a.base,'HEAD'],cwd=ROOT,text=True).strip()==a.base
changed=[]
for name,digest in frozen.items():
    old=subprocess.check_output(['git','show',LOCAL+':'+name],cwd=ROOT)
    new=(ROOT/name).read_bytes()
    if old!=new:
        assert new.replace(b'0.1.27-dev',b'0.1.26-dev').replace(b'project(aioi VERSION 0.1.27 ',b'project(aioi VERSION 0.1.26 ')==old,name
        changed.append(name)
receipt=dict(status='incomplete',pre_push_main=a.base,local_validated_commit=LOCAL,version=VERSION,source=frozen,version_only_files=changed,driver_sha256=fair.sha(__file__),delivery_entry_sha256=fair.sha(entry),standing_helper=dict(path=fair.__file__,sha256=fair.sha(fair.__file__)),commands=[])
def save():fair.dump(OUT/'receipt.json',receipt)
env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
def run(name,command,environment=env,cwd=ROOT):
    assert delivery.inventory()==frozen
    command=list(map(str,command));start=time.monotonic();print(name,flush=True)
    with (OUT/(name+'.log')).open('x') as log:r=subprocess.run(command,cwd=cwd,env=environment,stdout=log,stderr=subprocess.STDOUT)
    receipt['commands'].append(dict(name=name,command=command,exit_code=r.returncode,wall_seconds=time.monotonic()-start));save();r.check_returncode()
save()
for phase in ['release','scalar']:
    run(phase,[sys.executable,entry,phase,OUT/phase,'--beagle',BEAGLE,'--version',VERSION,'--cmake',CMAKE,'--ctest',CMAKE.with_name('ctest'),'--parallel','2'])
# Follow the existing publication wrappers' macOS sanitizer configuration.
# Full LeakSanitizer remains enabled by the unchanged hosted Ubuntu workflow.
safety=dict(env,ASAN_OPTIONS='detect_leaks='+('0' if sys.platform=='darwin' else '1')+':detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
receipt['sanitizer']=dict(environment={k:safety[k] for k in ['ASAN_OPTIONS','UBSAN_OPTIONS']},limits='macOS arm64 ASan/UBSan does not claim Linux LeakSanitizer; the unchanged hosted Ubuntu safety job enables detect_leaks=1.')
safe=OUT/'safety/build'
run('safety-configure',[CMAKE,'-S',ROOT,'-B',safe,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_BEAGLE_SOURCE_DIR='+str(BEAGLE)],safety)
run('safety-build',[CMAKE,'--build',safe,'--parallel','2'],safety)
run('safety-tests',[CMAKE.with_name('ctest'),'--test-dir',safe,'--output-on-failure','--parallel','2'],safety)
clean=dict(env,PATH='/nonexistent')
for key in ['PYTHONPATH','LD_LIBRARY_PATH','DYLD_LIBRARY_PATH','LD_PRELOAD']:clean.pop(key,None)
work=OUT/'empty-path';work.mkdir()
run('installed-empty-path-contract',[CMAKE,'-DAIOI_EXECUTABLE='+str(OUT/'release/install/bin/aioi'),'-DAIOI_EXPECTED_VERSION='+VERSION,'-P',ROOT/'tests/integration/version_contract.cmake'],clean,work)
engine=OUT/'release/build/aioi';before=fair.engine(engine);receipt['engine']=before;save()
validator=jsonschema.Draft202012Validator(fair.read(ROOT/'schemas/run.schema.json'))
old_rows=fair.read(STUDY/'timing-dna50-gc-confirm/attempts.json');confirmed=[]
for model in ['DTL','DTLX']:
    old=next(r for r in old_rows if r['method']==model and r['variant']=='gc' and r['repeat']==1)
    old_folder=Path(old['measurement']['folder']);assert fair.inventory(old_folder)==old['inventory']
    folder=OUT/'dna-confirm'/model
    command=list(old['command']);command[0]=str(engine);command[command.index('--prefix')+1]=str(folder/'aioi')
    measurement=fair.execute(command,folder,time.perf_counter()+120)
    assert measurement['status']=='success',measurement
    doc=fair.read(folder/'aioi.run.json');validator.validate(doc)
    assert abs(doc['final_reconciliation_log_difference'])<=1e-7
    assert measurement['process_peak_rss_bytes']<=doc['memory']['limit_bytes']
    assert measure.signature(folder)[0]==measure.signature(old_folder)[0]
    confirmed.append(dict(model=model,measurement=measurement,inventory=fair.inventory(folder),exact=True,reference_folder=str(old_folder),reference_measurement_date='2026-10-28 JST',limits='Single version-metadata regression check, not a fresh speedup estimate.'))
receipt['dna_confirm']=confirmed;save()
suite=fair.read(STUDY/'five-suite.json');suite.update(timing_epoch='entry-budget-publication-20261029-0.1.27',description='Unchanged112-input/20-family/all-five standing cohort, actual0.1.27-dev binary, fresh timing epoch, no imported/reused timings.')
fair.dump(OUT/'five-suite.json',suite)
run('five',[sys.executable,DATA/'benchmarks/generax/fair_compare.py','--aioi',engine,'--generax',DATA/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--suite',OUT/'five-suite.json','--directory',OUT/'five','--cache',OUT/'five-cache','--no-import'])
verifier.verify(OUT/'five',OUT/'five-audit.json')
assert fair.read(OUT/'five-audit.json')['all_inferences_success']
assert fair.read(OUT/'five-audit.json')['reused']==0
old={(r['dataset'],r['method'],r['repetition']):r for r in fair.read(STUDY/'five/product/results.json')};exact=0
for r in fair.read(OUT/'five/results.json'):
    if not r['method'].startswith('aioi'):continue
    baseline=old[(r['dataset'],r['method'],r['repetition'])]
    assert r['status']==baseline['status']=='success'
    assert measure.signature(Path(r['folder']))[0]==measure.signature(Path(baseline['folder']))[0]
    exact+=1
receipt['standing_exact_native_pairs']=exact;assert exact==336
bundle=ROOT/'aioi_codex_spec_v0.3.0';manifest=fair.read(bundle/'manifest_sha256.json')['files']
for name in ['manifest_sha256.json',*manifest]:
    assert (bundle/name).read_bytes()==subprocess.check_output(['git','show',a.base+':aioi_codex_spec_v0.3.0/'+name],cwd=ROOT)
assert fair.engine(engine)==before and delivery.inventory()==frozen
receipt.update(status='pass',bundle_files=len(manifest)+1,release=fair.read(OUT/'release/receipt.json')['status'],scalar=fair.read(OUT/'scalar/receipt.json')['status'],five_audit=fair.read(OUT/'five-audit.json'),five_summary=fair.read(OUT/'five/summary.json'),installed_binary_sha256=fair.sha(OUT/'release/install/bin/aioi'))
save();print('All publication checks passed',flush=True)
