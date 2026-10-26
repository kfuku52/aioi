#!/usr/bin/env python3
"""Exact, fixed-work paired measurements against an explicit integration base."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use the shared serial runner'
p=argparse.ArgumentParser(description=__doc__)
for name in ('baseline-source','baseline-build','candidate-source','candidate-build','directory'):
    p.add_argument('--'+name,type=Path,required=True)
o=p.parse_args();out=o.directory;out.mkdir(parents=True,exist_ok=False)
here=Path(__file__).resolve().parent
commands=[]
def save(name,value): (out/name).write_text(json.dumps(value,indent=2)+'\n')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def run(label,args,timeout=120):
    args=list(map(str,args));started=time.time();p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    (out/(label+'.stdout')).write_text(p.stdout);(out/(label+'.stderr')).write_text(p.stderr)
    commands.append(dict(label=label,argv=args,returncode=p.returncode,started_unix=started));save('commands.json',commands)
    p.check_returncode();return p.stdout
flags=['/usr/bin/c++','-O3','-DNDEBUG','-std=c++20','-I'+str(o.candidate_source/'include')]
engines={}
for variant,source,build in [('baseline',o.baseline_source,o.baseline_build),('candidate',o.candidate_source,o.candidate_build)]:
    engines[variant]={}
    opt=source/'src/search/optimize.cpp'
    for suffix,extra in [('',[]),('-alloc',['-DALLOCATION_PROBE'])]:
        binary=out/(variant+'-optimizer'+suffix)
        run(variant+'-optimizer'+suffix+'-build',flags+extra+[here/'optimizer_driver.cpp',opt,'-o',binary])
        engines[variant]['optimizer'+suffix]=binary
    binary=out/(variant+'-sequence')
    run(variant+'-sequence-build',flags+[here/'sequence_driver.cpp',build/'libaioi_core.a',build/'lib/libhmsbeagle.1.dylib','-Wl,-rpath,'+str(build/'lib'),'-o',binary])
    engines[variant]['sequence']=binary
    run(variant+'-sequence-verify',[binary,'verify'])
assert (out/'baseline-sequence-verify.stdout').read_bytes()==(out/'candidate-sequence-verify.stdout').read_bytes()
baseline_opt=(out/'baseline-opt.cpp');baseline_opt.write_text((o.baseline_source/'src/search/optimize.cpp').read_text().replace('namespace aioi {','namespace aioi_p09_baseline {\nusing aioi::VectorMaximum; using aioi::ScalarMaximum;',1))
for label,driver,extra in [('optimizer-exact',here/'optimizer_driver.cpp',['-DVERIFY_BASELINE']),('optimizer-append',here/'append_gradient.cpp',[])]:
    binary=out/label
    run(label+'-build',flags+extra+[driver,o.candidate_source/'src/search/optimize.cpp',baseline_opt,'-o',binary]);run(label,[binary])
cells=[]
for kind in ('quadratic','analytic','curved'):
    for n in (4,12):cells.append(dict(name=f'optimizer-{kind}-{n}',kind='optimizer',function=kind,dimensions=n,count=100,iterations=60))
for name,mode,datatype,taxa,sites,count,edits in [('beagle-dna-64','beagle','dna',64,512,1120,'all'),('beagle-aa-32','beagle','aa',32,256,272,'all'),('native-dna-all-128','native','dna',128,512,200,'all'),('native-dna-single-128','native','dna',128,512,4200,'single'),('native-aa-control','native','aa',32,256,128,'all')]:
    cells.append(dict(name=name,kind='sequence',mode=mode,datatype=datatype,taxa=taxa,sites=sites,count=count,edits=edits))
protocol=dict(registered_before_timing=True,cells=cells,series='Two independent panels; warmup1 and7 alternating fresh-process pairs in every cell',gate='Each changed family needs CPU ratio<=.95 and>=6 wins in both panels in an affected cell; investigate consistent>3% regression in controls. Output/work equality mandatory.',metric='CPU and wall separately; process peak RSS. Calibrate only baseline CPU>=1s before candidate timing.',flags=flags)
save('protocol-before-calibration.json',protocol)
def args(cell,variant,allocation=False):
    key=cell['kind']+('-alloc' if allocation else '')
    if cell['kind']=='optimizer':return [engines[variant][key],cell['function'],cell['dimensions'],cell['count'],cell['iterations'],cell['name']]
    return [engines[variant][key]]+[cell[k] for k in ('mode','datatype','taxa','sites','count','edits','name')]
for cell in cells:
    for attempt in range(4):
        value=json.loads(run('calibrate-'+cell['name']+'-'+str(attempt),args(cell,'baseline')))
        if value['cpu_seconds']>=1:cell['calibrated_baseline_cpu']=value['cpu_seconds'];break
        cell['count']=math.ceil(cell['count']*1.25/max(value['cpu_seconds'],1e-5))
    else: raise AssertionError('Baseline calibration failed')
save('protocol.json',protocol)
allocation=[]
for cell in cells:
    if cell['kind']!='optimizer':continue
    small=dict(cell,count=10)
    pair={v:json.loads(run('alloc-'+cell['name']+'-'+v,args(small,v,True))) for v in engines}
    assert pair['baseline']['digest']==pair['candidate']['digest']
    allocation.append(dict(cell=cell['name'],**pair))
save('allocations.json',allocation)
raw=[];summary=[]
for panel in (1,2):
    for cell in cells:
        for rep in range(-1,7):
            pair={}
            for variant in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
                label=f'panel{panel}-{cell["name"]}-{variant}-{rep}';start=time.monotonic()
                value=json.loads(run(label,args(cell,variant)))
                row=dict(panel=panel,cell=cell['name'],kind=cell['kind'],variant=variant,rep=rep,process_wall=time.monotonic()-start,**value)
                raw.append(row);pair[variant]=row;save('raw.json',raw);print(label,flush=True)
            keys=('digest','evaluation_calls','analytic_calls') if cell['kind']=='optimizer' else ('digest','matrix_updates')
            assert all(pair['baseline'][key]==pair['candidate'][key] for key in keys)
        rows=[r for r in raw if r['panel']==panel and r['cell']==cell['name'] and r['rep']>=0]
        base={r['rep']:r for r in rows if r['variant']=='baseline'}
        wall='optimizer_wall_seconds' if cell['kind']=='optimizer' else 'public_call_seconds'
        keys=['cpu_seconds',wall,'process_wall','peak_rss_bytes']
        ratios={k:[r[k]/base[r['rep']][k] for r in rows if r['variant']=='candidate'] for k in keys}
        summary.append(dict(panel=panel,cell=cell['name'],kind=cell['kind'],wall_metric=wall,median_ratio={k:statistics.median(x) for k,x in ratios.items()},cpu_wins=sum(x<1 for x in ratios['cpu_seconds']),cpu_losses=sum(x>1 for x in ratios['cpu_seconds']),baseline_median={k:statistics.median(r[k] for r in base.values()) for k in keys}))
        save('summary.json',summary)
decisions={}
for family in ('optimizer','sequence'):
    decisions[family]=all(any(r['kind']==family and r['panel']==panel and r['median_ratio']['cpu_seconds']<=.95 and r['cpu_wins']>=6 and (family=='optimizer' or r['cell'].startswith('native-dna')) for r in summary) for panel in (1,2))
    decisions[family]=decisions[family] and not any(r['kind']==family and r['median_ratio']['cpu_seconds']>1.03 and r['cpu_losses']>=6 for r in summary)
save('decisions.json',decisions)
save('binary-inventory.json',{str(v):sha(v) for group in engines.values() for v in group.values()})
assert all(decisions.values()),'Inspect candidate/regression before publication'
