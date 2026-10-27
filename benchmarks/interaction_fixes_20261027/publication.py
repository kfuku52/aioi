"""Validate the two versioned optimizations against the fixed published parent."""
import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f


def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use the shared run_serial.py gateway'
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['output','beagle','generax','cmake']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--base',required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    version=re.search(r'project\(aioi VERSION ([0-9.]+)',(ROOT/'CMakeLists.txt').read_text())[1]+'-dev'
    spec=importlib.util.spec_from_file_location('delivery_entry',ROOT/'benchmarks/large_aa_full_20261023/delivery.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    frozen=module.inventory()
    assert not (out/'receipt.json').exists(), 'Preserve prior publication attempts'
    receipt=dict(status='incomplete',base=a.base,version=version,source=frozen,
                 driver_sha256=f.sha(Path(__file__)),commands=[])
    env=dict(os.environ)
    safety_env=dict(env,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
    def save():f.dump(out/'receipt.json',receipt)
    def run(label,command,cwd=ROOT,environment=env):
        assert module.inventory()==frozen, 'Native source changed during publication validation'
        command=list(map(str,command));started=time.monotonic();print(label,flush=True)
        with (out/(label+'.log')).open('x') as log:
            result=subprocess.run(command,cwd=cwd,env=environment,stdout=log,stderr=subprocess.STDOUT)
        receipt['commands'].append(dict(name=label,command=command,exit_code=result.returncode,wall_seconds=time.monotonic()-started))
        save();result.check_returncode()
    release=f.read(out/'release/receipt.json')
    assert release['source']==frozen
    failed=[r for r in release['commands'] if r['exit_code']]
    if release['status']=='pass':
        assert not failed
        receipt['release_validation']=dict(status='pass',receipt_sha256=f.sha(out/'release/receipt.json'))
    else:
        assert len(failed)==1 and failed[0]['name']=='reference-tests'
        retry=(out/'release/reference-retry.log').read_text()
        assert '100% tests passed' in retry and 'out of 9' in retry
        assert '9 tests failed out of 95' in (out/'release/reference-tests.log').read_text()
        receipt['release_recovery']=dict(status='pass',original_receipt_sha256=f.sha(out/'release/receipt.json'),
            failed_scope='Nine development references, missing scipy/jsonschema import paths',
            repair='Explicit development PYTHONPATH; only the nine failed tests rerun',
            retry_log_sha256=f.sha(out/'release/reference-retry.log'),native_tests=75,reference_total=95,
            environment={k:env.get(k) for k in ['PYTHONPATH']})
    # Existing entrypoint is authoritative for native/scalar/install/version checks.
    run('scalar',[sys.executable,ROOT/'benchmarks/large_aa_full_20261023/delivery.py','scalar',out/'scalar',
        '--beagle',a.beagle,'--version',version,'--cmake',a.cmake,'--ctest',a.cmake.with_name('ctest'),'--parallel','4'])
    safety=out/'safety/build'
    run('safety-configure',[a.cmake,'-S',ROOT,'-B',safety,'-DCMAKE_BUILD_TYPE=Debug','-DCMAKE_CXX_FLAGS_DEBUG=-g -O1',
        '-DBUILD_TESTING=ON','-DAIOI_BUILD_BENCHMARKS=ON','-DAIOI_ENABLE_SANITIZERS=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF',
        '-DAIOI_BEAGLE_SOURCE_DIR='+str(a.beagle)],environment=safety_env)
    run('safety-build',[a.cmake,'--build',safety,'--parallel','4'],environment=safety_env)
    run('safety-tests',[a.cmake.with_name('ctest'),'--test-dir',safety,'--output-on-failure','--parallel','4'],environment=safety_env)
    receipt['safety_environment']={k:safety_env[k] for k in ['ASAN_OPTIONS','UBSAN_OPTIONS']};save()
    build=out/'release/build';control=out/'control';control.mkdir()
    flags_text=(build/'CMakeFiles/aioi_core.dir/flags.make').read_text();flags=[]
    for key in ['CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS']:
        flags+=shlex.split(re.search(r'^'+key+r' = (.*)$',flags_text,re.M)[1])
    compiler=re.search(r'^CMAKE_CXX_COMPILER:FILEPATH=(.*)$',(build/'CMakeCache.txt').read_text(),re.M)[1]
    objects=[];sources={}
    base_cmake=subprocess.check_output(['git','show',a.base+':CMakeLists.txt'],cwd=ROOT,text=True)
    base_version=re.search(r'project\(aioi VERSION ([0-9.]+)',base_cmake)[1]+'-dev'
    for name in ['sequence/likelihood','reconciliation/undated']:
        text=subprocess.check_output(['git','show',a.base+':src/'+name+'.cpp'],cwd=ROOT,text=True)
        text=text.replace(base_version,version)
        source=control/(Path(name).name+'.cpp');source.write_text(text)
        obj=source.with_suffix('.o');objects.append(obj);sources[name]=f.sha(source)
        run('control-'+Path(name).name,[compiler,*flags,'-c',source,'-o',obj],cwd=build)
    link=shlex.split((build/'CMakeFiles/aioi.dir/link.txt').read_text())
    link[link.index('-o')+1]=str(control/'aioi')
    index=next(i for i,v in enumerate(link) if v.endswith('libaioi_core.a'));link[index:index]=list(map(str,objects))
    link.append('-Wl,-map,'+str(control/'link.map'));run('control-link',link,cwd=build)
    mapping=(control/'link.map').read_text()
    for obj in objects:
        assert str(obj) in mapping
        assert not re.search(r'libaioi_core\.a(?:\[\d+\])?\('+re.escape(obj.stem)+r'\.cpp\.o\)',mapping)
    (out/'lib').symlink_to(build/'lib',target_is_directory=True)
    engines={v:f.engine(binary) for v,binary in [('baseline',control/'aioi'),('candidate',build/'aioi')]}
    assert engines['baseline']['libraries']==engines['candidate']['libraries']
    receipt['control']=dict(base=a.base,same_version=version,source_sha256=sources,engines=engines,
        flags=flags,same_headers=True,link_map_sha256=f.sha(control/'link.map'),
        changed_translation_units=['src/sequence/likelihood.cpp','src/reconciliation/undated.cpp'])
    save()
    for variant in ['baseline','candidate']:
        for name in ['substitution','zero_transfer']:
            command=[compiler,*flags,HERE/(name+'.cpp')]
            if variant=='baseline':command+=objects
            command += [build/'libaioi_core.a',build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib'),
                        '-pthread','-o',out/(variant+'-'+name)]
            run(variant+'-'+name,command,cwd=build)
    run('micro',[sys.executable,HERE/'micro.py','--artifacts',out,'--directory',out/'micro'])
    pairs=ROOT/'benchmarks/sequence_performance_20261026/cli/run.py'
    run('cli-pilot',[sys.executable,pairs,'--baseline',control/'aioi','--candidate',build/'aioi',
        '--directory',out/'cli-pilot','--epoch','pilot'])
    run('cli-confirmation',[sys.executable,pairs,'--baseline',control/'aioi','--candidate',build/'aioi',
        '--directory',out/'cli-confirmation','--epoch','confirmation','--pilot-directory',out/'cli-pilot'])
    suite=f.read(ROOT/'benchmarks/sequence_performance_20261026/five_suite.json')
    suite.update(timing_epoch='interaction-publication-20261027-'+version,
        description='Versioned AA-basis/zero-transfer increment; unchanged standing112-input/20-family five-method scope.')
    f.dump(out/'five-suite.json',suite)
    run('five',[sys.executable,ROOT/'benchmarks/generax/fair_compare.py','--suite',out/'five-suite.json',
        '--aioi',build/'aioi','--generax',a.generax,'--directory',out/'five','--cache',out/'five-cache','--no-import'])
    run('five-audit',[sys.executable,ROOT/'benchmarks/sequence_performance_20261026/verify_five.py',
        '--panel',out/'five','--output',out/'five-audit.json'])
    assert f.read(out/'five-audit.json')['all_inferences_success']
    for variant,binary in [('baseline',control/'aioi'),('candidate',build/'aioi')]:
        assert f.engine(binary)==engines[variant]
    bundle=ROOT/'aioi_codex_spec_v0.3.0';manifest=f.read(bundle/'manifest_sha256.json')['files']
    assert all(f.sha(bundle/path)==digest for path,digest in manifest.items())
    for name in ['manifest_sha256.json',*manifest]:
        assert (bundle/name).read_bytes()==subprocess.check_output(['git','show',a.base+':aioi_codex_spec_v0.3.0/'+name],cwd=ROOT)
    receipt.update(status='pass',binary_sha256=f.sha(build/'aioi'),bundle_files=len(manifest),
                   micro=f.read(out/'micro/summary.json'),five_audit=f.read(out/'five-audit.json'))
    save();print('Publication gates passed',flush=True)


if __name__=='__main__':main()
