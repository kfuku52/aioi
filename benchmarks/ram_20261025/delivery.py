#!/usr/bin/env python3
"""Required repository delivery checks, installation, and fresh five-method run."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
SHARED=Path('/opt/benchmark/user/repos/aioi')
CMAKE=SHARED/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
DEPS=['/opt/benchmark/user/worktrees/snapshot/venv/lib/python3.14/site-packages',
      '/opt/benchmark/user/miniforge3-arm64/lib/python3.14/site-packages',str(SHARED/'.bench-deps/python')]
def main():
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    assert (OUT/'selection-ready.json').is_file(),'Complete candidate selection before delivery checks'
    frozen=json.loads((OUT/'candidate-v2-source-manifest.json').read_text())
    receipt=OUT/'delivery.json';assert not receipt.exists(),'Preserve earlier delivery attempts'
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(DEPS),OMP_NUM_THREADS='1',
             OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    safety=dict(env,ASAN_OPTIONS='detect_leaks=0:detect_container_overflow=1:halt_on_error=1',
                UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
    common=['-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON',
            '-DAIOI_BEAGLE_SOURCE_DIR='+str(SHARED/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')]
    rows=[]
    def run(name,command,environment=env):
        assert all(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest for path,digest in frozen.items())
        print('delivery',name,flush=True);start=time.monotonic()
        with (OUT/(name+'.log')).open('w') as log:
            result=subprocess.run(list(map(str,command)),env=environment,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        rows.append(dict(name=name,command=list(map(str,command)),exit_code=result.returncode,wall_seconds=time.monotonic()-start))
        receipt.write_text(json.dumps(dict(status='incomplete',commands=rows),indent=2)+'\n')
        if result.returncode:raise SystemExit(result.returncode)
    release,sanitize=OUT/'after',OUT/'sanitize'
    run('native-configure',[CMAKE,'-S',ROOT,'-B',release,'-DCMAKE_BUILD_TYPE=Release','-DAIOI_ENABLE_REFERENCE_TESTS=OFF',*common])
    run('native-build',[CMAKE,'--build',release,'--parallel','2'])
    run('native-tests',[CMAKE.with_name('ctest'),'--test-dir',release,'--output-on-failure','--parallel','2'])
    run('install',[CMAKE,'--install',release,'--prefix',OUT/'install'])
    clean={k:v for k,v in env.items() if k not in ('PYTHONPATH','DYLD_LIBRARY_PATH','LD_LIBRARY_PATH','LD_PRELOAD')}
    run('installed-contract',[CMAKE,'-DAIOI_EXECUTABLE='+str(OUT/'install/bin/aioi'),
                             '-DAIOI_EXPECTED_VERSION=0.1.8-dev','-P',ROOT/'tests/integration/version_contract.cmake'],clean)
    run('reference-configure',[CMAKE,'-S',ROOT,'-B',release,'-DCMAKE_BUILD_TYPE=Release',
                              '-DAIOI_ENABLE_REFERENCE_TESTS=ON','-DPython3_EXECUTABLE='+sys.executable,*common])
    run('reference-build',[CMAKE,'--build',release,'--parallel','2'])
    run('reference-tests',[CMAKE.with_name('ctest'),'--test-dir',release,'--output-on-failure','--parallel','2'])
    run('sanitize-configure',[CMAKE,'-S',ROOT,'-B',sanitize,'-DCMAKE_BUILD_TYPE=Debug',
                             '-DCMAKE_CXX_FLAGS_DEBUG=-g -O1',
                             '-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_ENABLE_SANITIZERS=ON',*common])
    run('sanitize-build',[CMAKE,'--build',sanitize,'--parallel','2'],safety)
    run('sanitize-tests',[CMAKE.with_name('ctest'),'--test-dir',sanitize,'--output-on-failure','--parallel','2'],safety)
    run('five-method',[sys.executable,ROOT/'benchmarks/generax/fair_compare.py',
                       '--aioi',release/'aioi','--generax',SHARED/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax',
                       '--suite',ROOT/'benchmarks/ram_20261025/fair_suite.json','--directory',OUT/'five',
                       '--cache',OUT/'five-cache','--no-import'])
    run('cli-pairs',[sys.executable,ROOT/'benchmarks/ram_20261025/cli_pairs.py'])
    run('independent-audit',[sys.executable,ROOT/'benchmarks/ram_20261025/audit.py'])
    assert all(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest for path,digest in frozen.items())
    receipt.write_text(json.dumps(dict(status='pass',commands=rows,
        binary_sha256=hashlib.sha256((release/'aioi').read_bytes()).hexdigest(),
        sanitizer_options={k:safety[k] for k in ('ASAN_OPTIONS','UBSAN_OPTIONS')}),indent=2)+'\n')
if __name__=='__main__':main()
