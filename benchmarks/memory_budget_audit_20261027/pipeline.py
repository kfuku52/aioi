"""Run the registered paired panels, sanitizer and standing five-method refresh."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();DATA=o.data_root.resolve();BASE=o.directory.resolve();HERE=Path(__file__).resolve().parent
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
common=['--data-root',str(DATA),'--directory',str(BASE)]
commands=[(panel,[sys.executable,HERE/'measure.py',*common,'--panel',panel]) for panel in ['dna-default','dna-auto','aa','prefix','large']]
commands += [('sanitize',[sys.executable,HERE/'validate.py',*common,'--phase','sanitize'])]
suite=json.loads((HERE/'five_suite.json').read_text());suite['timing_epoch']='memory-budget-audit-20261027-0.1.26';(BASE/'five-suite.json').write_text(json.dumps(suite,indent=2)+'\n')
commands += [('five',[sys.executable,DATA/'benchmarks/generax/fair_compare.py','--aioi',BASE/'install/bin/aioi','--suite',BASE/'five-suite.json','--directory',BASE/'five','--cache',BASE/'five-cache','--no-import'])]
commands += [('five-audit',[sys.executable,DATA/'benchmarks/dtlx_speed_validation_20261027/verify_five.py','--panel',BASE/'five','--output',BASE/'five-audit.json'])]
env=dict(os.environ,PYTHONPATH=str(DATA/'.bench-deps/dtlx-python')+':'+str(DATA/'.bench-deps/python'))
receipt=[]
for name,args in commands:
 with (BASE/('pipeline-'+name+'.log')).open('w') as log:r=subprocess.run(list(map(str,args)),cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
 receipt.append(dict(name=name,command=list(map(str,args)),exit_code=r.returncode));(BASE/'pipeline.json').write_text(json.dumps(receipt,indent=2)+'\n');print(name,r.returncode,flush=True);r.check_returncode()
