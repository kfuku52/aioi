#!/usr/bin/env python3
"""Observe allocations for exactly one gradient, plus unchanged controls."""
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BUILD=OUT/'build'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
rows=[];passed=True
for function,dimensions in [('quadratic',1),('quadratic',4),('quadratic',12),('analytic',4)]:
    group={}
    for variant in ['baseline','candidate']:
        binary=BUILD/(variant+'-probe');command=[str(binary),function,str(dimensions),'1','0','one-gradient']
        p=subprocess.run(command,text=True,capture_output=True)
        r=dict(function=function,dimensions=dimensions,variant=variant,command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
        try:r['metrics']=json.loads(p.stdout)
        except Exception:r['metrics']=None
        group[variant]=r;rows.append(r)
    a=group['baseline'];b=group['candidate'];valid=all(x['exit_code']==0 and x['metrics'] for x in [a,b])
    exact=valid and all(a['metrics'][k]==b['metrics'][k] for k in ['digest','optimizer_calls','evaluation_calls','analytic_calls'])
    allocations=valid and (b['metrics']['cpp_allocations']<a['metrics']['cpp_allocations'] if function=='quadratic' and dimensions>1 else b['metrics']['cpp_allocations']==a['metrics']['cpp_allocations'])
    passed=passed and exact and allocations
result=dict(status='pass' if passed else 'fail',rows=rows)
(OUT/'single-gradient-allocations.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));raise SystemExit(0 if passed else 1)
