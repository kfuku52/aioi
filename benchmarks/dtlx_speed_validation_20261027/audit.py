"""Untimed bit, budget and allocation-failure audits on frozen libraries."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('--candidate',default='c');p.add_argument('--candidate-source',type=Path);p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
base=ROOT/'benchmarks/results/dtlx-speed-validation-20261027'
rows=[]
for variant in ['baseline',o.candidate]:
    build=ROOT/('build-dtlx-speed-'+variant+'-20261027')
    source=(o.candidate_source or base/'candidate-source') if variant!='baseline' else base/'baseline-source'
    for kind,driver in [('reference',Path(__file__).with_name('reference_driver.cpp')),
                        ('lru',Path(__file__).with_name('lru_failure.cpp'))]:
        binary=out/(variant+'-'+kind)
        command=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64',
            '-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I',str(source/'include'),str(driver),
            str(build/'libaioi_core.a'),'-L',str(build/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(build/'lib'),'-ldl','-pthread','-o',str(binary)]
        r=subprocess.run(command,capture_output=True,text=True);(out/(binary.name+'-compile.log')).write_text(r.stdout+r.stderr)
        rows.append(dict(kind='compile',command=command,exit_code=r.returncode));f.dump(out/'attempts.json',rows);r.check_returncode()
        for operation in (['verify','failure','budget-shrink'] if kind=='reference' else ['lru-failure']):
            args=[str(binary)]+([] if kind=='lru' else [operation]);folder=out/(variant+'-'+operation)
            r=f.execute(args,folder,time.perf_counter()+180)
            row=dict(variant=variant,operation=operation,measurement=r,inventory=f.inventory(folder));rows.append(row)
            f.dump(out/'attempts.json',rows);print(variant,operation,r['status'],flush=True)
summary=dict(statuses=[dict(variant=r['variant'],operation=r['operation'],status=r['measurement']['status']) for r in rows if 'measurement' in r])
for operation in ['verify','budget-shrink']:
    a,b=[(out/(v+'-'+operation)/'stdout.log') for v in ['baseline',o.candidate]]
    if operation=='verify':summary['verify_exact']=a.read_bytes()==b.read_bytes()
    else:
        ignored={'working_bytes','peak_rss_bytes','bucket_inspection_available','compact_buckets','raw_buckets','bucket_bytes'}
        import json
        docs=[[{k:v for k,v in json.loads(line).items() if k not in ignored} for line in p.read_text().splitlines()] for p in [a,b]]
        summary['budget_exact']=docs[0]==docs[1]
f.dump(out/'summary.json',summary)
assert summary['verify_exact'] and summary['budget_exact'],'Numerical audit differs'
assert all(r['measurement']['status']=='success' for r in rows if 'measurement' in r and r['variant']!= 'baseline'),'Candidate failed audit'
