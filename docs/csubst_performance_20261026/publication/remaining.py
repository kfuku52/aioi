from pathlib import Path
import os,json,subprocess,hashlib

ROOT=Path('/opt/benchmark/user/repos/aioi');OUT=Path(__file__).resolve().parent;SRC=OUT/'source'
PY=Path('/opt/benchmark/python/bin/python3')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
frozen=json.loads((OUT/'validation-source-manifest.json').read_text())
assert all(hashlib.sha256((SRC/p).read_bytes()).hexdigest()==h for p,h in frozen['files'].items())
commands=json.loads((OUT/'commands.json').read_text())
assert [(c['name'],c['exit_code']) for c in commands if c['exit_code']] == [('standing-five',1)]
assert json.loads((OUT/'fixture-repair.json').read_text())['inference_runs_before_repair']==0
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/python')+':'+str(ROOT/'.bench-deps/dtlx-python'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def run(name,args):
    print(name,flush=True)
    with (OUT/(name+'.log')).open('x') as log:
        p=subprocess.run(list(map(str,args)),cwd=SRC,env=env,stdout=log,stderr=subprocess.STDOUT)
    commands.append(dict(name=name,args=list(map(str,args)),exit_code=p.returncode))
    (OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if p.returncode:raise SystemExit('Required check failed: '+name)
run('standing-five-retry1',[PY,SRC/'benchmarks/generax/fair_compare.py','--aioi',OUT/'build/aioi','--generax',ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--directory',OUT/'five','--cache',OUT/'five-cache','--timing-epoch','csubst-publication-0.1.16-20261026-v1','--no-import'])
run('standing-five-audit',[PY,SRC/'benchmarks/generax/fair_compare_verify.py','--directory',OUT/'five','--cache',OUT/'five-cache','--output',OUT/'five-audit.json'])
print('All remaining publication checks passed',flush=True)

# All measurement/audit logs are now stable; package evidence under the same lease.
with (OUT/'finalization.log').open('x') as log:
    result=subprocess.run([str(PY),str(OUT/'finalize.py')],cwd=SRC,env=env,stdout=log,stderr=subprocess.STDOUT)
if result.returncode:raise SystemExit('Publication evidence finalization failed; see finalization.log')
