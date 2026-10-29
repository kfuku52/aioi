"""Recover compact remote results, verify, and inspect without replacing epochs."""
import argparse
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
p=argparse.ArgumentParser();p.add_argument('name',choices=['build','infer-DTL','infer-DTLX']);p.add_argument('--epoch',default='');o=p.parse_args()
folder=BASE/('shiro-'+o.name+('-'+o.epoch if o.epoch else ''));folder.mkdir(exist_ok=False)
archive=folder/'results.tar.gz';remote='/opt/benchmark/compute/benchmark_work/aioi-efficiency-three-20261028/'+o.name+'-results.tar.gz'
subprocess.run(['scp','-o','BatchMode=yes','compute.example.invalid:'+remote,str(archive)],check=True,timeout=90)
with tarfile.open(archive) as stream:stream.extractall(folder,filter='data')
record=dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),inventory={str(x.relative_to(folder)):hashlib.sha256(x.read_bytes()).hexdigest() for x in folder.rglob('*') if x.is_file()},failed=(folder/'failure.json').exists())
(folder/'recovery.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='inventory'},indent=2))
if record['failed']:print((folder/'failure.json').read_text())
