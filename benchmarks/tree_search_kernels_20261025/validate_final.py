#!/usr/bin/env python3
"""Build and validate immutable baseline/final exports under the shared gateway."""
import argparse,concurrent.futures,json,os,re,subprocess,threading,time
from pathlib import Path
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();out=o.directory.resolve()
cmake=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';ctest=cmake.with_name('ctest')
python=Path('/opt/benchmark/python/bin/python3')
beagle=ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/python')+':'+str(ROOT/'.bench-deps/dtlx-python'))
receipt=[];lock=threading.Lock()
def run(name,argv,extra=None):
 start=time.monotonic()
 with (out/(name+'.log')).open('w') as f:r=subprocess.run(list(map(str,argv)),stdout=f,stderr=subprocess.STDOUT,env=dict(env,**(extra or {})))
 item=dict(name=name,argv=list(map(str,argv)),exit_code=r.returncode,seconds=time.monotonic()-start)
 with lock:
  receipt.append(item);(out/'final-validation-commands.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(item),flush=True);assert r.returncode==0,name
 return out/(name+'.log')
def configure_build(which,source,build,options):
 run(which+'-configure',[cmake,'-S',source,'-B',build,'-DAIOI_BEAGLE_SOURCE_DIR='+str(beagle),*options])
 argv=[cmake,'--build',build,'--parallel','4']
 if which=='baseline-final':argv+=['--target','aioi']
 run(which+'-build',argv)
before=out/'main-0.1.7-source';after=out/'final-source';bb=out/'main-0.1.7-build';ab=out/'final-release';sb=out/'final-sanitize-o1'
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 futures=[pool.submit(configure_build,'baseline-final',before,bb,['-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=OFF','-DAIOI_BUILD_BENCHMARKS=OFF','-DAIOI_ENABLE_REFERENCE_TESTS=OFF']),pool.submit(configure_build,'selected-final',after,ab,['-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+str(python)])]
 for future in futures:future.result()
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 safety=pool.submit(configure_build,'selected-safety',after,sb,['-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-g -O1','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF'])
 normal=pool.submit(run,'selected-final-tests',[ctest,'--test-dir',ab,'--output-on-failure','--no-tests=error','--parallel','2'])
 safety.result();normal.result()
run('selected-safety-tests',[ctest,'--test-dir',sb,'--output-on-failure','--no-tests=error','--parallel','2'],dict(ASAN_OPTIONS='halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1'))
for name in ['selected-final-tests','selected-safety-tests']:
 text=(out/(name+'.log')).read_text();m=re.search(r'100% tests passed, 0 tests failed out of (\d+)',text);assert m and int(m[1])>=55,(name,text[-200:])
for name,build in [('engine-before-main-0.1.7',bb),('engine-after-0.1.8',ab)]:
 assert not (out/name).exists();run(name+'-install',[cmake,'--install',build,'--prefix',out/name]);run(name+'-version',[out/name/'bin/aioi','--version'])
print('Final immutable builds, complete tests and installations passed',flush=True)
