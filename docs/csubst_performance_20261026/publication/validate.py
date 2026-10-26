from pathlib import Path
import os,json,subprocess,sys,hashlib,statistics,shutil,filecmp
ROOT=Path('/opt/benchmark/user/repos/aioi');OUT=ROOT/'.validation/csubst-push-20261026';SRC=OUT/'source';BEFORE=OUT/'before-source'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake';CTEST=CMAKE.with_name('ctest');PY=Path('/opt/benchmark/python/bin/python3')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/python')+':'+str(ROOT/'.bench-deps/dtlx-python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
commands=[]
def run(name,args,extra=None):
    print(name,flush=True)
    with (OUT/(name+'.log')).open('x') as f:
        p=subprocess.run(list(map(str,args)),cwd=SRC,env=dict(env,**(extra or {})),stdout=f,stderr=subprocess.STDOUT)
    commands.append(dict(name=name,args=list(map(str,args)),exit_code=p.returncode))
    (OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if p.returncode:raise SystemExit('Required check failed: '+name)
release=OUT/'build';control=OUT/'before-build';safe=OUT/'sanitize';install=OUT/'install'
beagle='-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')
run('release-configure',[CMAKE,'-S',SRC,'-B',release,'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF',beagle])
run('release-build',[CMAKE,'--build',release,'--parallel','6'])
run('native-tests',[CTEST,'--test-dir',release,'--output-on-failure','--parallel','2'])
run('install',[CMAKE,'--install',release,'--prefix',install])
run('installed-version',[install/'bin/aioi','--version'])
clean_env={k:v for k,v in env.items() if k not in ['PYTHONPATH','DYLD_LIBRARY_PATH','LD_LIBRARY_PATH','LD_PRELOAD']}
print('installed-version-contract',flush=True)
with (OUT/'installed-version-contract.log').open('x') as log:
    command=list(map(str,[CMAKE,'-DAIOI_EXECUTABLE='+str(install/'bin/aioi'),'-DAIOI_EXPECTED_VERSION=0.1.16-dev','-P',SRC/'tests/integration/version_contract.cmake']))
    check=subprocess.run(command,cwd=OUT,env=clean_env,stdout=log,stderr=subprocess.STDOUT)
commands.append(dict(name='installed-version-contract',args=command,exit_code=check.returncode))
(OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
if check.returncode:raise SystemExit('Required check failed: installed-version-contract')
run('reference-configure',[CMAKE,'-S',SRC,'-B',release,'-DAIOI_BUILD_BENCHMARKS=OFF','-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+str(PY)])
run('reference-build',[CMAKE,'--build',release,'--parallel','6'])
run('reference-tests',[CTEST,'--test-dir',release,'--output-on-failure','--parallel','2','-R','reference'])
run('sanitize-configure',[CMAKE,'-S',SRC,'-B',safe,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-g -O1','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON',beagle])
run('sanitize-build',[CMAKE,'--build',safe,'--parallel','6'])
run('sanitize-tests',[CTEST,'--test-dir',safe,'--output-on-failure','--parallel','2'],dict(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1'))
run('before-configure',[CMAKE,'-S',BEFORE,'-B',control,'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=OFF','-DAIOI_BUILD_BENCHMARKS=OFF','-DAIOI_ENABLE_REFERENCE_TESTS=OFF',beagle])
run('before-build',[CMAKE,'--build',control,'--parallel','6','--target','aioi'])
# Identical harness source, interfaces, SDK and optimization for the two actual libraries.
flags=['/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I'+str(SRC/'include')]
for name,build in [('before',control),('after',release)]:
    run(name+'-replay-build',flags+[SRC/'benchmarks/csubst_20261026/contraction_replay.cpp',build/'libaioi_core.a','-L'+str(build/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(build/'lib'),'-o',OUT/(name+'-replay')])
checks=[]
for model in ['JC','JC+I','GTR+G4+I','HKY+G8+I','LG','LG+G4+I','WAG+G8+I','LG+G16+I']:
    for shape in ['balanced','ladder']:
        for name in ['before','after']:
            run(model+'-'+shape+'-'+name,[OUT/(name+'-replay'),'verify','aa' if model.startswith(('LG','WAG')) else 'dna',model,8,24,1,8,shape])
        a=OUT/(model+'-'+shape+'-before.log');b=OUT/(model+'-'+shape+'-after.log');same=filecmp.cmp(a,b,shallow=False)
        checks.append(dict(model=model,shape=shape,exact=same,transcript_sha256=hashlib.sha256(a.read_bytes()).hexdigest()))
        if not same:raise SystemExit('Publication-base profile bits differ: '+model+' '+shape)
(OUT/'exact-profiles.json').write_text(json.dumps(checks,indent=2)+'\n')
# Prespecified inputs and fixed work; five alternating process pairs per AA size.
samples=[]
for tips,sites,edits in [(16,512,177),(64,1024,58)]:
    for rep in range(5):
        values={}
        for name in (['before','after'] if rep%2==0 else ['after','before']):
            label=f'measure-{tips}-{rep}-{name}';run(label,[OUT/(name+'-replay'),'measure','aa','LG+G4+I',tips,sites,1,edits,'balanced'])
            values[name]=json.loads((OUT/(label+'.log')).read_text())
        assert all(values['before'][k]==values['after'][k] for k in ['count','digest','digests','patterns','edits'])
        samples.append(dict(tips=tips,sites=sites,rep=rep,wall_ratio=values['after']['seconds'][0]/values['before']['seconds'][0],values=values))
(OUT/'paired-aa.json').write_text(json.dumps(samples,indent=2)+'\n')
medians={str(tips):statistics.median(r['wall_ratio'] for r in samples if r['tips']==tips) for tips in [16,64]}
(OUT/'paired-aa-summary.json').write_text(json.dumps(medians,indent=2)+'\n')
# A new binary and epoch require fresh keys; all five methods keep the standing suite.
run('standing-five',[PY,SRC/'benchmarks/generax/fair_compare.py','--aioi',release/'aioi','--generax',ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--directory',OUT/'five','--cache',OUT/'five-cache','--timing-epoch','csubst-publication-0.1.16-20261026-v1','--no-import'])
run('standing-five-audit',[PY,SRC/'benchmarks/generax/fair_compare_verify.py','--directory',OUT/'five','--cache',OUT/'five-cache','--output',OUT/'five-audit.json'])
print('All publication checks passed',medians,flush=True)
