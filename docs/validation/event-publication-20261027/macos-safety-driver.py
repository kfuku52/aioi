from pathlib import Path
import importlib.util,os,json,subprocess,time,sys
root=Path.cwd();out=root/'benchmarks/results/event-publication-20261027/safety';out.mkdir(parents=True,exist_ok=False)
spec=importlib.util.spec_from_file_location('entry',root/'benchmarks/large_aa_full_20261023/delivery.py');entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)
frozen=entry.inventory();cmake=Path('/tmp/aioi-event-tools/cmake/data/bin/cmake');build=out/'build';env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1');rows=[]
assert sys.platform=='darwin'
commands=[('configure',[cmake,'-S',root,'-B',build,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-g -O1','-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412']),('build',[cmake,'--build',build,'--parallel','4']),('native-tests',[cmake.with_name('ctest'),'--test-dir',build,'--output-on-failure','--parallel','4'])]
for name,argv in commands:
 assert entry.inventory()==frozen
 start=time.monotonic();argv=list(map(str,argv))
 with (out/(name+'.log')).open('x') as log:p=subprocess.run(argv,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,argv=argv,exit_code=p.returncode,wall_seconds=time.monotonic()-start));(out/'receipt.json').write_text(json.dumps(dict(status='pass' if p.returncode==0 and name=='native-tests' else 'incomplete',phase='macOS ASan/UBSan',source=frozen,commands=rows,LSan='Unsupported on macOS; established repository Mac safety path; strict Linux LSan remains in CI'),indent=2)+'\n');print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
assert entry.inventory()==frozen
