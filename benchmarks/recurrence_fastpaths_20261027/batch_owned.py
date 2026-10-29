"""Fair preallocated scalar/batch comparison, with extra boundary verification."""
import argparse
from collections import Counter
import os
from pathlib import Path
import statistics
import subprocess
import time
from run import ROOT,HERE,BASE,f

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
binaries={};receipts=[]
for v in ['baseline','ci2']:
    source=BASE/(v+'-source');binary=out/('batch-'+v);binaries[v]=binary
    command=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64',
        '-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I',str(source/'include')]
    if v=='ci2':command+=['-DAIOI_BATCH_SOLVER']
    command+=[str(HERE/'batch_driver_owned.cpp'),str(BASE/'engines'/v/'libaioi_core.a'),'-L',str(ROOT/'build-recurrence-baseline-20261027/lib'),
        '-lhmsbeagle','-Wl,-rpath,'+str(ROOT/'build-recurrence-baseline-20261027/lib'),'-ldl','-pthread','-o',str(binary)]
    with (out/('build-'+v+'.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    receipts.append(dict(command=command,exit_code=r.returncode));f.dump(out/'builds.json',receipts)
    if r.returncode:raise SystemExit(r.returncode)
cells=[dict(id=f's{n}-w{width}-{shape}',args=[str(n),str(width),str(6000 if n==50 else 600),shape])
    for n in [50,1000] for width in [4,8] for shape in ['balanced','comb'] if not(n==1000 and shape=='comb')]
protocol=dict(cells=cells,engines={v:f.engine(b) for v,b in binaries.items()},host=f.host(),
    script_sha256={str(q):f.sha(q) for q in [Path(__file__),HERE/'batch_driver_owned.cpp']},
    improvement_gate=.95,per_cell_max=1.05,warmups=1,repeats=7,
    note='Scalar output vector is reserved once, matching batch output ownership; constructor/factorization shared equally; original strict gate plus near-critical two-leaf/nonfinite corpus before timing')
f.dump(out/'protocol.json',protocol);verification={}
for v,b in binaries.items():
    folder=out/('verify-'+v);m=f.execute([str(b),'verify'],folder,time.perf_counter()+180)
    verification[v]=dict(measurement=m,inventory=f.inventory(folder),sha256=f.sha(folder/'stdout.log'),summary=(folder/'stdout.log').read_text().splitlines()[-1])
exact=verification['baseline']['sha256']==verification['ci2']['sha256']
f.dump(out/'verification.json',dict(exact=exact,records=verification))
rows=[];pairs=[]
for i,c in enumerate(cells):
    for rep in range(8):
        for v in (list(binaries) if (i+rep)%2==0 else list(reversed(binaries))):
            rows.append(dict(cell=c['id'],repeat=rep,warmup=rep==0,variant=v,status='not-run',reason='pending' if exact else 'strict numerical gate failed'))
f.dump(out/'attempts.json',rows)
if not exact:
    f.dump(out/'summary.json',dict(adopt=False,reason='strict numerical gate failed',planned=len(rows),statuses={'not-run':len(rows)}));raise SystemExit(0)
for i,c in enumerate(cells):
    for rep in range(8):
        rr=[r for r in rows if r['cell']==c['id'] and r['repeat']==rep]
        for r in rr:
            folder=out/'runs'/f'{i:02d}-{rep}-{r["variant"]}';r['command']=[str(binaries[r['variant']])]+c['args']
            r['measurement']=f.execute(r['command'],folder,time.perf_counter()+120);r['status']=r['measurement']['status'];r['inventory']=f.inventory(folder)
            if r['status']=='success':r['result']=f.read(folder/'stdout.log')
            f.dump(out/'attempts.json',rows)
        by={r['variant']:r for r in rr};pair=dict(cell=c['id'],repeat=rep,warmup=rep==0)
        pair['exact']=all(r['status']=='success' for r in rr) and all(by['baseline']['result'][k]==by['ci2']['result'][k] for k in ['checksum','solves'])
        if pair['exact']:
            for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                x,y=[by[v]['measurement'][k] for v in binaries];pair[k+'_ratio']=y/x if x and y else None
            pair['inner_ratio']=by['ci2']['result']['seconds']/by['baseline']['result']['seconds']
        pairs.append(pair);f.dump(out/'pairs.json',pairs)
summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
for c in cells:
    pp=[r for r in pairs if r['cell']==c['id'] and not r['warmup']];entry=dict(exact=sum(r['exact'] for r in pp),pairs=len(pp))
    if all(r['exact'] for r in pp):
        for k in ['wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio','inner_ratio']:
            vv=[r[k] for r in pp if r[k] is not None];entry[k]=statistics.median(vv) if vv else None
    summary['cells'][c['id']]=entry
summary['gate']=all(r['inner_ratio']<=1.05 for r in summary['cells'].values()) and statistics.geometric_mean(r['inner_ratio'] for r in summary['cells'].values())<=.95
f.dump(out/'summary.json',summary)
print(summary,flush=True)
