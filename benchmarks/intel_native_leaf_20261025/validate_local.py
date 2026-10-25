"""Run CMake/CTest and unchanged standing five-method regression, under shared locks."""
from pathlib import Path
import fcntl,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'benchmarks/results/intel-native-leaf-20261025';DATA=Path('/opt/benchmark/user/repos/aioi');CMAKE=DATA/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
locks=[]
for name in ['performance-adoption-20261022','performance-round2-20261023']:
 f=(DATA/'benchmarks/results'/name/'execution.lock').open('a+');fcntl.flock(f,fcntl.LOCK_EX);locks.append(f)
env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/python')+':'+str(DATA/'.bench-deps/dtlx-python'))
build=OUT/'candidate-mac';prefix=OUT/'candidate-install';receipt=[]
def run(name,cmd,cwd=ROOT):
 with (OUT/(name+'.log')).open('x') as log:r=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
 receipt.append(dict(name=name,command=list(map(str,cmd)),exit_code=r.returncode));(OUT/'local-checks.json').write_text(json.dumps(receipt,indent=2)+'\n');print(name,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
run('mac-configure',[CMAKE,'-S',ROOT,'-B',build,'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BEAGLE_SOURCE_DIR='+str(DATA/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')])
run('mac-build',[CMAKE,'--build',build,'--parallel','2']);run('mac-native',[CMAKE.with_name('ctest'),'--test-dir',build,'--output-on-failure','--parallel','2']);native=sha(build/'aioi')
run('reference-configure',[CMAKE,'-S',ROOT,'-B',build,'-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+sys.executable]);run('reference-build',[CMAKE,'--build',build,'--parallel','2']);assert sha(build/'aioi')==native
run('reference-tests',[CMAKE.with_name('ctest'),'--test-dir',build,'--output-on-failure','--parallel','2','-R','reference'])
run('install',[CMAKE,'--install',build,'--prefix',prefix]);probe=OUT/'installed-probe';probe.mkdir()
run('installed-contract',[CMAKE,'-DAIOI_EXECUTABLE='+str(prefix/'bin/aioi'),'-DAIOI_EXPECTED_VERSION=0.1.12-dev','-P',ROOT/'tests/integration/version_contract.cmake'],probe)
run('five-standing',[sys.executable,ROOT/'benchmarks/generax/fair_compare.py','--suite',ROOT/'benchmarks/generax/fair_suite.json','--aioi',prefix/'bin/aioi','--generax',DATA/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--directory',OUT/'five-standing','--cache',OUT/'five-cache','--timing-epoch','intel-native-leaf-0.1.12-20261026','--no-import'])
(OUT/'local-complete.json').write_text(json.dumps({'status':'pass','binary_sha256':sha(prefix/'bin/aioi'),'reference_registration_leaves_binary_identical':True,'checks':receipt},indent=2)+'\n')
