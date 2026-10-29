"""Submit only this study's scratch jobs; never expand sources in home."""
import argparse
import json
import subprocess
from pathlib import Path
BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
p=argparse.ArgumentParser();p.add_argument('mode',choices=['build','infer']);p.add_argument('--model',choices=['DTL','DTLX']);p.add_argument('--epoch',default='');o=p.parse_args()
record=json.loads((BASE/'remote-transport.json').read_text());home='/opt/benchmark/compute/benchmark_work/aioi-efficiency-three-20261028'
if o.mode=='build':
    subprocess.run(['scp','-o','BatchMode=yes',str(BASE/'source.tar.gz'),'compute.example.invalid:'+home+'/source.tar.gz'],check=True,timeout=90)
name=('build' if o.mode=='build' else 'infer-'+o.model)+('-'+o.epoch if o.epoch else '')
assert o.mode!='infer' or o.model
driver="import hashlib,sys,tarfile;from pathlib import Path;p=Path("+repr(home+'/source.tar.gz')+");assert hashlib.sha256(p.read_bytes()).hexdigest()=="+repr(record['sha256'])+";a=tarfile.open(p);code=a.extractfile('remote.py').read();sys.argv=['remote.py',"+repr(o.mode)+",'--home',"+repr(home)+( ",'--model',"+repr(o.model) if o.model else '')+"];exec(compile(code,'remote.py','exec'))"
program="""import json,os,pathlib,pwd,shlex,subprocess
assert pwd.getpwuid(os.getuid()).pw_name=='benchmark-user'
folder=pathlib.Path(TASK_DIRECTORY)
body='#!/bin/bash\\nset -euo pipefail\\nexport LC_ALL=C\\n/usr/local/package/python/3.12.0/bin/python3 -I -B -u -c '+shlex.quote(DRIVER)+'\\n'
args=['qsub','-terse','-m','n','-r','n','-cwd','-q','mjobs.q','-l',RESOURCES,'-N','aioi-eff-'+NAME,'-o',str(folder/(NAME+'.log')),'-j','y']
if MODE=='build':args+=['-pe','def_slot','2']
r=subprocess.run(args,input=body,stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,cwd=str(folder),timeout=30)
print(json.dumps(dict(command=args,body=body,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,persistent_items=len(list(folder.iterdir()))),indent=2))
"""
resources='cpu_arch=xeon,mem_req=4G,s_vmem=4G,h_rt='+('00:30:00' if o.mode=='build' else '01:00:00')
program='TASK_DIRECTORY='+repr(home)+'\nDRIVER='+repr(driver)+'\nMODE='+repr(o.mode)+'\nNAME='+repr(name)+'\nRESOURCES='+repr(resources)+'\n'+program
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','compute.example.invalid','python3','-'],input=program,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=60)
(BASE/('shiro-submit-'+name+'.stderr')).write_text(r.stderr);r.check_returncode()
result=json.loads(r.stdout);(BASE/('shiro-submit-'+name+'.json')).write_text(json.dumps(result,indent=2)+'\n');assert result['exit_code']==0,result
print(name,result['stdout'].strip(),result['persistent_items'],flush=True)
