#!/usr/bin/env python3
"""Build all native core objects consistently instrumented; retain mixed failure."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,time
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
root=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent
out=root/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
frozen=out.parent/'baseline-source';source=out/'sanitizer-full-source';build=out/'sanitizer-full-build'
if build.exists():
    previous=json.loads((out/'sanitizer-full-validation.json').read_text())
    assert previous[-1]['status']=='failed','Preserve an active or successful full sanitizer run.'
    (out/'sanitizer-full-validation-initial.json').write_text(json.dumps(previous,indent=2)+'\n')
    for name in ['configure','build']:
        path=out/('sanitizer-full-'+name+'.log')
        if path.exists():shutil.copyfile(path,out/('sanitizer-full-'+name+'-initial.log'))
    assert (source/'src/sequence/likelihood.cpp').read_bytes()==(out/'source/src/sequence/likelihood.cpp').read_bytes()
else:
    shutil.copytree(frozen,source)
    shutil.copyfile(out/'source/src/sequence/likelihood.cpp',source/'src/sequence/likelihood.cpp')
    with (source/'CMakeLists.txt').open('a') as f:
        f.write('\nadd_executable(aioi_canonical_verification "'+str(here/'driver.cpp')+'" "'+str(out/'frozen_reference.cpp')+'")\ntarget_link_libraries(aioi_canonical_verification PRIVATE aioi_core)\n')
cmake=root/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
commands=[]
def run(name,cmd,timeout=600):
    start=time.perf_counter()
    with (out/('sanitizer-full-'+name+'.log')).open('w') as f:
        try:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout);status='success' if p.returncode==0 else 'failed';code=p.returncode
        except subprocess.TimeoutExpired:status='timeout';code=None
    commands.append({'name':name,'command':cmd,'status':status,'exit_code':code,'wall_seconds':time.perf_counter()-start})
    (out/'sanitizer-full-validation.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(name,status,flush=True)
    if status!='success':raise SystemExit(1)
run('configure',[str(cmake),'-S',str(source),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O1 -g -DNDEBUG',
                 '-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BUILD_BENCHMARKS=OFF','-DBUILD_TESTING=ON',
                 '-DAIOI_BEAGLE_SOURCE_DIR='+str(root/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')])
run('build',[str(cmake),'--build',str(build),'--parallel','2','--target','aioi_canonical_verification','aioi_root_stream_tests','aioi_model_tests','aioi_spr_stream_tests','aioi_perturb_tests'])
run('verify',[str(build/'aioi_canonical_verification'),'verify'])
run('native-stream-tests',[str(cmake.with_name('ctest')),'--test-dir',str(build),'--output-on-failure','-R','^(root_stream|model|spr_stream|perturb)_correctness$'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=[here/'driver.cpp',out/'frozen_reference.cpp',source/'src/sequence/likelihood.cpp',build/'aioi_canonical_verification',build/'libaioi_core.a']
(out/'sanitizer-full-manifest.json').write_text(json.dumps({'reason':'Initial mixed sanitized/unsanitized archive produced libc++ vector container annotation mismatch in CandidateTraversal; full core and BEAGLE instrumentation avoids mixed inline definitions without disabling checks.',
 'sanitizers':'address,undefined; container overflow detection retained','compile_optimization':'-O1 -g -DNDEBUG','commands':commands,
 'hashes':{str(p.relative_to(root)):sha(p) for p in paths}},indent=2)+'\n')
