from pathlib import Path
import datetime,hashlib,importlib.util,json,os,subprocess,sys,time
R=Path.cwd();O=R/'benchmarks/results/benchmark-publication-20261029-v028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
C=Path('/tmp/aioi-event-tools/cmake/data/bin/cmake');B=Path('/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')
entry=R/'benchmarks/large_aa_full_20261023/delivery.py';spec=importlib.util.spec_from_file_location('delivery_entry',entry);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);frozen=mod.inventory()
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
receipt=dict(status='incomplete',version='0.1.28-dev',pre_push_main=json.loads((O/'preflight.json').read_bytes())['destination_pre_push_sha256'],source=frozen,entrypoint_sha256=hashlib.sha256(entry.read_bytes()).hexdigest(),commands=[],started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
def save():(O/'gate-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
def run(name,argv,environment=env,cwd=R):
 assert mod.inventory()==frozen
 argv=list(map(str,argv));print(name,'start',flush=True);start=time.monotonic()
 with (O/(name+'.log')).open('x')as log:result=subprocess.run(argv,env=environment,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
 receipt['commands'].append(dict(name=name,argv=argv,exit_code=result.returncode,seconds=time.monotonic()-start,log_sha256=hashlib.sha256((O/(name+'.log')).read_bytes()).hexdigest()));save();print(name,'exit',result.returncode,flush=True)
 if result.returncode:raise SystemExit(result.returncode)
save()
run('benchmark-unit-tests',[sys.executable,'-B','-m','unittest','-v','latest_six_refresh_tests','latest_six_boxplot_tests','rf_power_tests','rf_power_analysis_tests','real_yeast_archive_export_tests','real_yeast_diagnosis_tests'],cwd=R/'benchmarks/generax')
for phase in ('release','scalar'):
 run(phase,[sys.executable,'-B',entry,phase,O/phase,'--beagle',B,'--version','0.1.28-dev','--cmake',C,'--ctest',C.with_name('ctest'),'--parallel','4'])
safety=dict(env,ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
receipt['sanitizer_environment']={k:safety[k]for k in ('ASAN_OPTIONS','UBSAN_OPTIONS')};receipt['sanitizer_limit']='macOS arm64 ASan/UBSan; Linux LeakSanitizer remains a hosted CI check.'
safe=O/'safety/build'
run('safety-configure',[C,'-S',R,'-B',safe,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-g -O1','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BEAGLE_SOURCE_DIR='+str(B)],safety)
run('safety-build',[C,'--build',safe,'--parallel','4'],safety)
run('safety-tests',[C.with_name('ctest'),'--test-dir',safe,'--output-on-failure','--parallel','4'],safety)
clean=dict(env,PATH='/nonexistent');clean.pop('PYTHONPATH',None)
for k in ('LD_LIBRARY_PATH','LD_PRELOAD','DYLD_LIBRARY_PATH'):clean.pop(k,None)
run('installed-empty-path-contract',[C,'-DAIOI_EXECUTABLE='+str(O/'release/install/bin/aioi'),'-DAIOI_EXPECTED_VERSION=0.1.28-dev','-P',R/'tests/integration/version_contract.cmake'],clean,cwd=O)
assert mod.inventory()==frozen
receipt.update(status='pass',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save();print('ALL PUBLICATION GATES PASSED',flush=True)
