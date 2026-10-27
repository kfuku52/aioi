"""Seal the first candidate, then validate uniform tail-block planning separately."""
import argparse,hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();DATA=o.data_root.resolve();BASE=o.directory.resolve();V2=BASE/'uniform-tail'
# Do not mutate native inputs while the first pipeline or its audits are active.
end=time.monotonic()+3600
while True:
 ready=all((BASE/path).is_file() for path in ['pipeline.json','probe/summary.json','ci-fix-checks/result.json'])
 if ready:
  pipe=json.loads((BASE/'pipeline.json').read_text())
  if pipe[-1]['name']=='five-audit':
   assert all(r['exit_code']==0 for r in pipe)
   assert json.loads((BASE/'probe/summary.json').read_text())['passed']
   assert json.loads((BASE/'ci-fix-checks/result.json').read_text())['exit_code']==0
   break
 if time.monotonic()>end:raise RuntimeError('First pipeline/audit prerequisites did not finish; preserve all stages')
 time.sleep(10)
lock=DATA/'benchmarks/performance_round2_20261023/run_serial.py';env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'))
records=[]
def run(name,args,locked=True):
 args=list(map(str,args));command=[sys.executable,str(lock),*args] if locked else args
 with (BASE/('tail-'+name+'.log')).open('w') as log:r=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
 records.append(dict(name=name,command=command,exit_code=r.returncode));(BASE/'tail-pipeline.json').write_text(json.dumps(records,indent=2)+'\n');print(name,r.returncode,flush=True);r.check_returncode()
common=['--data-root',DATA,'--directory',BASE]
run('initial-audit',[sys.executable,HERE/'audit.py',*common]);run('initial-readout',[sys.executable,HERE/'readout.py','--directory',BASE],False)
frozen=BASE/'first-candidate-source';shutil.copytree(BASE/'baseline-source',frozen)
for name in json.loads((BASE/'final-source.json').read_text()):
 dest=frozen/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
for name in json.loads((BASE/'ci-fix-source.json').read_text()):shutil.copy2(ROOT/name,frozen/name)
p=ROOT/'src/numerics/memory.cpp';s=p.read_text();needle='        if(p.block_patterns>=64) p.block_patterns-=p.block_patterns%64;'
replacement=needle+'''
        // Keep the same number of blocks, but choose equal shapes when the
        // pattern count permits it. A 192+64 tail would otherwise rebuild
        // both workspaces; 128+128 can reuse one backend and its matrices.
        const auto blocks=1+(r.patterns-1)/p.block_patterns;
        const auto uniform=1+(r.patterns-1)/blocks;
        if(r.patterns%uniform==0) p.block_patterns=uniform;'''
assert 'const auto uniform=1+(r.patterns-1)/blocks;' not in s, 'Replay the first candidate (350ae38), or build the final source directly'
assert needle in s;p.write_text(s.replace(needle,replacement))
p=ROOT/'tests/unit/memory_budget_tests.cpp';s=p.read_text();needle='    std::size_t checks=0;'
extra='''    {
        aioi::MemoryRequest r;r.limit=48*MiB;r.resident=2*MiB;r.sequences=8;r.patterns=256;
        r.states=20;r.categories=5;r.species_nodes=15;r.infer=r.optimize_branches=r.root_diagnostics=true;
        const auto plan=aioi::plan_memory(r);
        expect(plan.streaming&&plan.block_patterns==128&&plan.planned_peak<=r.limit,"Unequal tail prevented workspace reuse");
        r.patterns=257;const auto prime=aioi::plan_memory(r);
        expect(prime.block_patterns>1&&prime.planned_peak<=r.limit,"Prime pattern count forced tiny blocks");
    }
'''
assert needle in s;p.write_text(s.replace(needle,extra+needle))
V2.mkdir(exist_ok=False)
for name in ['baseline-build','baseline-source','baseline-commit.txt','pre-push-base.txt','ci-fix-checks','ci-fix-source.json','upstream-reference-failure.log']:(V2/name).symlink_to(BASE/name)
common=['--data-root',DATA,'--directory',V2]
run('build',[sys.executable,HERE/'build.py',*common,'--variant','release'])
run('release',[sys.executable,HERE/'validate.py',*common,'--phase','release'])
run('aa',[sys.executable,HERE/'measure.py',*common,'--panel','aa'])
run('sanitize',[sys.executable,HERE/'validate.py',*common,'--phase','sanitize'])
suite=json.loads((HERE/'five_suite.json').read_text());suite['timing_epoch']='memory-budget-uniform-tail-20261027-0.1.26';(V2/'five-suite.json').write_text(json.dumps(suite,indent=2)+'\n')
run('five',[sys.executable,DATA/'benchmarks/generax/fair_compare.py','--aioi',V2/'install/bin/aioi','--suite',V2/'five-suite.json','--directory',V2/'five','--cache',V2/'five-cache','--no-import'])
run('five-audit',[sys.executable,DATA/'benchmarks/dtlx_speed_validation_20261027/verify_five.py','--panel',V2/'five','--output',V2/'five-audit.json'])
run('probe',[sys.executable,HERE/'probe.py','--directory',V2])
run('audit',[sys.executable,HERE/'audit.py',*common,'--panel','aa'])
