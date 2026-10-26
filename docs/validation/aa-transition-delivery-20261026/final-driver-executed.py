import collections,datetime,json,os,re,runpy,subprocess,sys,time
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert subprocess.check_output(['git','ls-remote','origin','refs/heads/main'],text=True).split()[0]==base
if '--no-settle' not in sys.argv:
 print('Allow the preceding serialized publication to settle before choosing the final base',flush=True)
 for _ in range(12):
  time.sleep(10)
  assert subprocess.check_output(['git','ls-remote','origin','refs/heads/main'],text=True).split()[0]==base,'Main advanced before final builds'
project_version=re.search(r'project\(aioi VERSION ([0-9.]+)',(ROOT/'CMakeLists.txt').read_text())[1]
base_version=re.search(r'project\(aioi VERSION ([0-9.]+)',subprocess.check_output(['git','show',base+':CMakeLists.txt'],text=True))[1]
version=project_version+'-dev'
out=ROOT/('.validation/aa-transition-delivery-20261026/publication-final-'+version);out.mkdir(exist_ok=False)
entry=ROOT/'benchmarks/large_aa_full_20261023/delivery.py';inventory=runpy.run_path(str(entry))['inventory']
frozen=inventory()
for name in frozen:
 current=(ROOT/name).read_bytes();old=subprocess.check_output(['git','show',base+':'+name])
 if name=='CMakeLists.txt':current=current.replace(('project(aioi VERSION '+project_version+' LANGUAGES CXX)').encode(),('project(aioi VERSION '+base_version+' LANGUAGES CXX)').encode())
 else:current=current.replace(version.encode(),(base_version+'-dev').encode())
 assert current==old,'Unexpected production/test/schema change: '+name
receipt=dict(status='incomplete',base_commit=base,version=version,production_scope='Only software version metadata; rejected optimization and its new test are absent',source=frozen,commands=[],driver_sha256=f.sha(Path(__file__)))
def save():f.dump(out/'receipt.json',receipt)
def run(name,args):
 assert inventory()==frozen
 assert subprocess.check_output(['git','ls-remote','origin','refs/heads/main'],text=True).split()[0]==base,'Main advanced'
 print(name,flush=True);start=time.monotonic();args=list(map(str,args))
 with (out/(name+'.log')).open('x') as log:p=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT)
 receipt['commands'].append(dict(name=name,argv=args,exit_code=p.returncode,wall_seconds=time.monotonic()-start,log_sha256=f.sha(out/(name+'.log'))));save()
 assert p.returncode==0,'Required final check failed: '+name
save()
assets=Path('/opt/benchmark/user/repos/aioi');tools=assets/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin';beagle=assets/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'
prior=f.read(ROOT/'.validation/aa-transition-delivery-20261026/run-v2/receipt.json')
for copied in prior['inputs']:
 assert all(f.sha(ROOT/copied['directory']/name)==h for name,h in copied['files'].items())
run('release',[sys.executable,entry,'release',out/'release','--beagle',beagle,'--version',version,'--cmake',tools/'cmake','--ctest',tools/'ctest','--parallel','4'])
suite=f.read(ROOT/'benchmarks/generax/fair_suite.json');suite['timing_epoch']='aa-transition-rejected-final-'+version+'-20261026-v1';f.dump(out/'fair_suite.json',suite)
data=f.datasets(suite);assert len(data)==112 and len({d['family'] for d in data})==20
run('five',[sys.executable,ROOT/'benchmarks/generax/fair_compare.py','--aioi',out/'release/build/aioi','--generax',assets/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--suite',out/'fair_suite.json','--directory',out/'five','--cache',out/'five-cache','--no-import'])
run('five-audit',[sys.executable,ROOT/'benchmarks/generax/fair_compare_verify.py','--directory',out/'five','--cache',out/'five-cache','--output',out/'five-audit.json'])
from conditions_verify import independent_sequence
rows=f.read(out/'five/results.json');maximum=0.;native=0
for row in rows:
 if row['status']!='success' or not row['method'].startswith('aioi'):continue
 folder=out/'five-cache/runs'/row['key'];r=f.read(folder/'aioi.run.json');assert r['software_version']==version
 delta=abs(independent_sequence(r,folder/'aioi.gene_tree.nwk')-r['scores']['log_sequence']);assert delta<1e-7
 maximum=max(maximum,delta);native+=1
f.dump(out/'sequence-audit.json',dict(status='pass',native_records=native,maximum_absolute_sequence_error=maximum,statuses=dict(collections.Counter(r['status'] for r in rows))))
assert inventory()==frozen
receipt.update(status='pass',engine=f.engine(out/'release/build/aioi'),five=f.read(out/'five/summary.json'),five_audit=f.read(out/'five-audit.json'),sequence_audit=f.read(out/'sequence-audit.json'),completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save()
print('Final publication source and actual binary passed',flush=True)

print("Final checks passed; holding the execution lock for publication review",flush=True)
for _ in range(300):
 if (out/"review-done").exists():break
 time.sleep(1)
else:raise SystemExit("Publication review lease expired")
