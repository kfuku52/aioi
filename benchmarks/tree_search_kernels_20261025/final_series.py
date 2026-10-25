#!/usr/bin/env python3
"""Serial final candidate, real-CLI, five-method and independent audit series."""
import argparse,json,os,subprocess,time
from pathlib import Path
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();out=o.directory.resolve()
python=Path('/opt/benchmark/python/bin/python3')
env=dict(os.environ,PYTHONPATH=str(ROOT/'.bench-deps/python')+':'+str(ROOT/'.bench-deps/dtlx-python'))
checks=json.loads((out/'final-validation-commands.json').read_text());assert all(r['exit_code']==0 for r in checks)
assert any(r['name']=='engine-after-0.1.8-version' for r in checks),'Complete all final validation first'
receipt=[]
def run(name,argv):
 started=time.monotonic()
 with (out/(name+'.log')).open('w') as f:r=subprocess.run(list(map(str,argv)),cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
 row=dict(name=name,argv=list(map(str,argv)),exit_code=r.returncode,seconds=time.monotonic()-started);receipt.append(row);(out/'final-series-commands.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(row),flush=True);assert r.returncode==0,name
before=out/'engine-before-main-0.1.7/bin/aioi';after=out/'engine-after-0.1.8/bin/aioi'
run('final-kernels-build',[python,HERE/'build.py','--source',out/'main-0.1.7-source','--build',out/'main-0.1.7-build','--candidate-build',out/'final-release','--directory',out/'final-kernels'])
run('final-kernel-measurements',[python,HERE/'measure.py','--kernels',out/'final-kernels','--directory',out/'final-kernel-measurements','--integrated','--include-roots','--calibration',out/'final-calibration.json'])
run('final-cli-pairs',[python,HERE/'cli_pairs.py','--baseline',before,'--aioi',after,'--directory',out/'final-cli-pairs'])
run('final-five',[python,ROOT/'benchmarks/generax/fair_compare.py','--suite',HERE/'five_suite.json','--aioi',after,'--generax',ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax','--directory',out/'five','--cache',out/'five-cache','--no-import'])
run('final-five-audit',[python,HERE/'audit.py','--directory',out/'five','--source',out/'final-source','--output',out/'five-audit.json'])
print('Final measurement and independent audit series passed',flush=True)
