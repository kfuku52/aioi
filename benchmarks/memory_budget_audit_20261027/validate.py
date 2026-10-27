"""CMake/CTest native, reference, sanitizer and installed delivery checks."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);p.add_argument('--phase',choices=['release','sanitize'],required=True);p.add_argument('--epoch',default='v1');o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use the existing run_serial.py'
DATA=o.data_root.resolve();BASE=o.directory.resolve();OUT=BASE/(o.phase+'-checks-'+o.epoch);OUT.mkdir(parents=True,exist_ok=False)
CMAKE=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';CTEST=CMAKE.with_name('ctest');BUILD=BASE/o.phase
commands=[];env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
if o.phase=='sanitize':env.update(ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
def run(name,args,environment=env):
 start=time.monotonic();args=list(map(str,args))
 with (OUT/(name+'.log')).open('w') as log:r=subprocess.run(args,cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT)
 commands.append(dict(name=name,command=args,exit_code=r.returncode,wall_seconds=time.monotonic()-start));(OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');print(name,r.returncode,flush=True);r.check_returncode()
common=['-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_BEAGLE_SOURCE_DIR='+str(DATA/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
if o.phase=='sanitize':
 run('configure',[CMAKE,'-S',ROOT,'-B',BUILD,*common,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF'])
 run('build',[CMAKE,'--build',BUILD,'--parallel','2'])
inventory=json.loads(subprocess.check_output([str(CTEST),'--test-dir',str(BUILD),'--show-only=json-v1'],env=env));(OUT/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
run('native-ctest',[CTEST,'--test-dir',BUILD,'--output-on-failure','--parallel','2'])
summary={'native_tests':len(inventory['tests']),'native_passed':True}
if o.phase=='release':
 run('reference-configure',[CMAKE,'-S',ROOT,'-B',BUILD,*common,'-DCMAKE_BUILD_TYPE=Release','-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+sys.executable])
 run('reference-build',[CMAKE,'--build',BUILD,'--parallel','2'])
 alltests=json.loads(subprocess.check_output([str(CTEST),'--test-dir',str(BUILD),'--show-only=json-v1'],env=env))
 summary['reference_tests']=len(alltests['tests'])-len(inventory['tests'])
 run('reference-ctest',[CTEST,'--test-dir',BUILD,'--output-on-failure','--parallel','2','-R','reference'])
 run('install',[CMAKE,'--install',BUILD,'--prefix',BASE/'install'])
 clean={k:v for k,v in env.items() if not k.startswith(('LD_','DYLD_','PYTHON'))};clean['PATH']=''
 run('installed-version',[BASE/'install/bin/aioi','--version'],clean)
 run('installed-contract',[CMAKE,'-DAIOI_EXECUTABLE='+str(BASE/'install/bin/aioi'),'-DAIOI_EXPECTED_VERSION=0.1.26-dev','-P',ROOT/'tests/integration/version_contract.cmake'],clean)
 run('installed-memory-contract',[CMAKE,'-DAIOI_EXECUTABLE='+str(BASE/'install/bin/aioi'),'-P',ROOT/'tests/integration/memory_budget_contract.cmake'],clean)
 summary['installed_sha256']=hashlib.sha256((BASE/'install/bin/aioi').read_bytes()).hexdigest()
manifest=json.loads((ROOT/'aioi_codex_spec_v0.3.0/manifest_sha256.json').read_text())
for path,expected in manifest['files'].items():assert hashlib.sha256((ROOT/'aioi_codex_spec_v0.3.0'/path).read_bytes()).hexdigest()==expected
summary['bundle_files']=len(manifest['files']);summary['passed']=True;(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
