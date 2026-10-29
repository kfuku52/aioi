"""Node-scratch-only Shirokane build/longer inference, Python3.12 stdlib."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')
def extract(archive,destination,prefixes=None):
    with tarfile.open(archive) as stream:
        members=[m for m in stream if prefixes is None or any(m.name.startswith(p) for p in prefixes)]
        stream.extractall(destination,members=members,filter='data')

p=argparse.ArgumentParser();p.add_argument('mode',choices=['build','infer']);p.add_argument('--home',type=Path,required=True);p.add_argument('--model',choices=['DTL','DTLX']);o=p.parse_args()
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
for key in ['LD_LIBRARY_PATH','LD_PRELOAD']:os.environ.pop(key,None)
temporary=os.environ.get('TMPDIR');assert temporary and Path(temporary).is_dir(),'A scheduler-owned scratch directory is required'
with tempfile.TemporaryDirectory(prefix='aioi-eff-',dir=temporary) as work:
    work=Path(work);records=[];error=None
    try:
        extract(o.home/'source.tar.gz',work,None if o.mode=='build' else ['inputs/','remote-protocol.json'])
        config=json.loads((work/'remote-protocol.json').read_text())
        metadata=dict(host=socket.gethostname(),platform=platform.platform(),machine=platform.machine(),tmpdir=temporary,python=platform.python_version(),compiler=subprocess.check_output(['/usr/local/package/gcc/13.2.0/bin/g++','--version'],text=True),job_id=os.environ.get('JOB_ID'),source_archive_sha256=sha(o.home/'source.tar.gz'))
        dump(work/'host.json',metadata)
        if o.mode=='build':
            os.environ.update(CC='/usr/local/package/gcc/13.2.0/bin/gcc',CXX='/usr/local/package/gcc/13.2.0/bin/g++')
            for source in [work/'baseline',work/'experimental']:
                cmake=source/'CMakeLists.txt'
                cmake.write_text(cmake.read_text()+'\n# Cluster build environment: use the installed GCC13 system runtime.\nset_property(TARGET aioi APPEND PROPERTY INSTALL_RPATH "/usr/local/package/gcc/13.2.0/lib64")\n')
                test=source/'tests/unit/memory_budget_tests.cpp';text=test.read_text()
                assert text.count('std::initializer_list<const char*>')==2
                test.write_text(text.replace('#include <cmath>','#include <array>\n#include <cmath>').replace('std::initializer_list<const char*>','std::array<const char*,3>'))
            dump(work/'build-environment-patch.json',dict(change='Append observed GCC13 system runtime to installed RPATH and replace conditional initializer_list test temporaries by owning std::array on both sources; inference source unchanged.',runtime='/usr/local/package/gcc/13.2.0/lib64',test_fix='Reduced GCC13 reproducer warns dangling-pointer and aborts134; std::array prints all6 names and exits0.'))
            for variant in ['baseline','stream','means','adaptive']:
                source=work/('baseline' if variant=='baseline' else 'experimental');build=work/'build'/variant;install=work/'package'/variant
                logdir=work/'logs'/variant;logdir.mkdir(parents=True)
                flags=' '.join('-DAIOI_EXP_'+n.upper()+'='+str(int(variant==n)) for n in ['stream','means','adaptive']) if variant!='baseline' else ''
                commands=[['cmake','-S',source,'-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BUILD_BENCHMARKS=ON','-DCMAKE_CXX_FLAGS='+flags,'-DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64','-DCMAKE_INSTALL_RPATH=$ORIGIN/../lib;/usr/local/package/gcc/13.2.0/lib64','-DAIOI_BEAGLE_SOURCE_DIR='+str(work/'beagle')],['cmake','--build',build,'--parallel','2'],['ctest','--test-dir',build,'--output-on-failure','--parallel','2'],['cmake','--install',build,'--prefix',install]]
                for index,command in enumerate(commands):
                    command=list(map(str,command));start=time.monotonic()
                    with (logdir/(str(index)+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
                    records.append(dict(variant=variant,command=command,exit_code=r.returncode,seconds=time.monotonic()-start));dump(work/'commands.json',records)
                    print(variant,index,r.returncode,flush=True);r.check_returncode()
                    if index==1:(logdir/'inventory.json').write_bytes(subprocess.check_output(['ctest','--test-dir',build,'--show-only=json-v1']))
            # Prove installed binaries resolve after their build trees vanish.
            shutil.rmtree(work/'build')
            fingerprints={}
            for variant in ['baseline','stream','means','adaptive']:
                binary=work/'package'/variant/'bin/aioi';version=subprocess.check_output([binary,'--version'],text=True)
                fingerprints[variant]=dict(version=version,files={str(x.relative_to(work/'package')):sha(x) for x in (work/'package'/variant).rglob('*') if x.is_file()},ldd=subprocess.check_output(['ldd',binary],text=True))
            dump(work/'package/fingerprints.json',fingerprints)
            with tarfile.open(o.home/'binaries.tar.gz','w:gz') as archive:archive.add(work/'package',arcname='package')
            dump(work/'build-result.json',dict(passed=True,fingerprints=fingerprints,host=metadata,binary_archive_sha256=sha(o.home/'binaries.tar.gz')))
        else:
            assert o.model
            extract(o.home/'binaries.tar.gz',work)
            fingerprints=json.loads((work/'package/fingerprints.json').read_text())
            for variant,fp in fingerprints.items():
                assert all(sha(work/'package'/name)==digest for name,digest in fp['files'].items())
            cell=config['cell'];paths={k:str(work/'inputs'/Path(v).name) for k,v in cell['paths'].items()}
            assert {k:sha(v) for k,v in paths.items()}==cell['sha256']
            results=work/'results';results.mkdir();rows=[]
            for variant in ['baseline','stream','means','adaptive']:
                folder=results/variant;folder.mkdir();binary=work/'package'/variant/'bin/aioi'
                args=[str(binary),'infer','--species-tree',paths['species'],'--gene-tree',paths['initial'],'--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype','aa','--model','LG+G4+I','--reconciliation',o.model,'--root-support','off','--prefix',str(folder/'aioi'),'--memory-limit',cell['memory_limit'],'--parameter-mode','ml','--root-search','all','--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-rounds','100','--max-evaluations','1000000000','--threads','1','--seed','0','--progress-log',str(folder/'progress.jsonl'),'--progress-interval','30']
                if o.model=='DTLX':args+=['--x-rate','auto']
                dump(folder/'command.json',args);start=time.monotonic();expired=False
                proc=subprocess.Popen(['/usr/bin/time','-v',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
                try:out,err=proc.communicate(timeout=600)
                except subprocess.TimeoutExpired:
                    expired=True
                    children=Path('/proc')/str(proc.pid)/'task'/str(proc.pid)/'children'
                    pids=[int(x) for x in children.read_text().split()] if children.exists() else []
                    for pid in pids:
                        try:
                            if os.getpgid(pid)==proc.pid:os.kill(pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                    try:out,err=proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);out,err=proc.communicate(timeout=5)
                elapsed=time.monotonic()-start;(folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
                peak=re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)',err)
                row=dict(variant=variant,method=o.model,status='timeout' if expired else 'success' if proc.returncode==0 else 'partial' if proc.returncode==6 else 'failed',exit_code=proc.returncode,wall_seconds=elapsed,peak_rss_bytes=int(peak[1])*1024 if peak else None,inventory={x.name:sha(x) for x in folder.iterdir() if x.is_file()})
                rows.append(row);dump(results/'attempts.json',rows);print(variant,o.model,row['status'],elapsed,flush=True)
            dump(work/'infer-result.json',dict(host=metadata,cell=cell,limits=config['limits'],rows=rows,binary_archive_sha256=sha(o.home/'binaries.tar.gz')))
    except Exception as exception:
        error=repr(exception);dump(work/'failure.json',dict(error=error,mode=o.mode,model=o.model));print(error,flush=True)
    finally:
        # Only logs/results/receipts persist; sources, object files and unpacked
        # executables remain in scheduler scratch and are always removed.
        name='build' if o.mode=='build' else 'infer-'+o.model
        with tarfile.open(o.home/(name+'-results.tar.gz'),'w:gz') as archive:
            for relative in ['host.json','commands.json','build-environment-patch.json','build-result.json','infer-result.json','failure.json','logs','results']:
                source=work/relative
                if source.exists():archive.add(source,arcname=relative)
        if error:raise SystemExit(1)
