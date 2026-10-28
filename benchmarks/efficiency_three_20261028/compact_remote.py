"""Keep this finished study in two verified files; touch no other directory."""
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
REMOTE='/opt/benchmark/compute/benchmark_work/aioi-efficiency-three-20261028'
JOBS=sorted({json.loads(p.read_text())['stdout'].strip() for p in BASE.glob('shiro-submit-*.json')})
def ssh(program):
 r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','compute.example.invalid','python3','-'],input='JOBS='+repr(JOBS)+'\nROOT='+repr(REMOTE)+'\n'+program,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=60)
 r.check_returncode();return json.loads(r.stdout)
common='''import hashlib,json,pathlib,subprocess,tarfile,datetime
p=pathlib.Path(ROOT)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def idle():
 for job in JOBS:
  r=subprocess.run(['qstat','-j',job],stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=10)
  assert r.returncode!=0 and ('do not exist' in r.stderr or 'does not exist' in r.stderr),(job,r.stderr)
idle()
'''
receipt=ssh(common+'''
assert not (p/'evidence.tar.gz').exists() and not (p/'evidence.json').exists()
files=sorted(p.iterdir());assert files and all(x.is_file() for x in files)
manifest={x.name:dict(bytes=x.stat().st_size,sha256=sha(x)) for x in files}
with tarfile.open(p/'evidence.tar.gz','w:gz') as t:
 for x in files:t.add(x,arcname=x.name,recursive=False)
with tarfile.open(p/'evidence.tar.gz') as t:
 assert {x.name:dict(bytes=x.size,sha256=hashlib.sha256(t.extractfile(x).read()).hexdigest()) for x in t}==manifest
receipt=dict(root=ROOT,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=JOBS,original_files=manifest,archive_sha256=sha(p/'evidence.tar.gz'),archive_bytes=(p/'evidence.tar.gz').stat().st_size,phase='archived-before-removal')
(p/'evidence.json').write_text(json.dumps(receipt,indent=2)+'\\n');print(json.dumps(receipt))
''')
folder=BASE/'shiro-compacted';folder.mkdir(exist_ok=False)
for name in ['evidence.tar.gz','evidence.json']:
 subprocess.run(['scp','-o','BatchMode=yes','compute.example.invalid:'+REMOTE+'/'+name,str(folder/name)],check=True,timeout=90)
assert hashlib.sha256((folder/'evidence.tar.gz').read_bytes()).hexdigest()==receipt['archive_sha256']
with tarfile.open(folder/'evidence.tar.gz') as t:
 assert {x.name:dict(bytes=x.size,sha256=hashlib.sha256(t.extractfile(x).read()).hexdigest()) for x in t}==receipt['original_files']
# Verify the recovered latest results/build are identical to the local audited copies.
for name,local in [('build-results.tar.gz','shiro-build-v2'),('infer-DTL-results.tar.gz','shiro-infer-DTL-mem256'),('infer-DTLX-results.tar.gz','shiro-infer-DTLX-mem256')]:
 assert receipt['original_files'][name]['sha256']==hashlib.sha256((BASE/local/'results.tar.gz').read_bytes()).hexdigest()
assert receipt['original_files']['source.tar.gz']['sha256']==json.loads((BASE/'remote-transport.json').read_text())['sha256']
final=ssh(common+'''
r=json.loads((p/'evidence.json').read_text());assert r['phase']=='archived-before-removal'
assert sha(p/'evidence.tar.gz')==r['archive_sha256']
assert {x.name for x in p.iterdir()}==set(r['original_files'])|{'evidence.tar.gz','evidence.json'}
assert all(sha(p/name)==info['sha256'] for name,info in r['original_files'].items())
for name in r['original_files']:(p/name).unlink()
r.update(phase='locally-recovered-and-verified-originals-removed',completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),remaining_files=sorted(x.name for x in p.iterdir()),persistent_file_count=2)
(p/'evidence.json').write_text(json.dumps(r,indent=2)+'\\n');print(json.dumps(r))
''')
(folder/'evidence.json').write_text(json.dumps(final,indent=2)+'\n')
print(json.dumps(dict(passed=True,remote=REMOTE,original_files=len(receipt['original_files']),remaining=final['remaining_files'],archive_bytes=final['archive_bytes'],local_archive=str(folder/'evidence.tar.gz')),indent=2))
