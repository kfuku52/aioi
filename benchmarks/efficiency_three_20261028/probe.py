"""Build probes with each CMake compiler/sysroot; compare exact transcripts."""
import argparse
import collections
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DATA=Path('/opt/benchmark/user/repos/aioi');BASE=DATA/'benchmarks/results/efficiency-three-20261028'
sys.path.insert(0,str(ROOT/'benchmarks/generax'));import fair_compare as f
p=argparse.ArgumentParser();p.add_argument('--epoch',default='v1');p.add_argument('--variants',nargs='+',default=['baseline','stream','means','adaptive']);o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
OUT=BASE/('probe-'+o.epoch);OUT.mkdir(exist_ok=False)
engine_paths=f.read(BASE/'engine-paths.json') if (BASE/'engine-paths.json').exists() else {v:str(BASE/'build-'/v/'aioi') for v in o.variants}
for variant in o.variants:
    build=Path(engine_paths[variant]).parent
    cache=(build/'CMakeCache.txt').read_text()
    def setting(name):
        match=re.search(r'^'+name+r':[^=]*=(.*)$',cache,re.M);return match[1] if match else ''
    source=Path(setting('CMAKE_HOME_DIRECTORY'))
    flags=['-DAIOI_EXP_'+name.upper()+'='+str(int(variant in [name,'combined'])) for name in ['stream','means','adaptive']]
    command=[setting('CMAKE_CXX_COMPILER'),'-std=c++20','-O3','-DNDEBUG','-isysroot',setting('CMAKE_OSX_SYSROOT'),*flags,'-I'+str(source/'include'),str(Path(__file__).with_name('stream_probe.cpp')),str(build/'libaioi_core.a'),str(build/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(build/'lib'),'-o',str(OUT/('stream-'+variant))]
    with (OUT/(variant+'-compile.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    f.dump(OUT/(variant+'-compile.json'),dict(command=command,exit_code=r.returncode));r.check_returncode()
    command=[setting('CMAKE_CXX_COMPILER'),'-std=c++20','-O3','-DNDEBUG','-isysroot',setting('CMAKE_OSX_SYSROOT'),*flags,'-I'+str(source/'include'),str(ROOT/'benchmarks/recipient_means_cache_20261027/driver.cpp'),str(build/'libaioi_core.a'),str(build/'lib/libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(build/'lib'),'-o',str(OUT/('means-'+variant))]
    with (OUT/(variant+'-means-compile.log')).open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    f.dump(OUT/(variant+'-means-compile.json'),dict(command=command,exit_code=r.returncode));r.check_returncode()
rows=[]
cells=[dict(kind='stream',id='tail-ambiguity',args=['8','257','64','12'],verify=True),dict(kind='stream',id='native64',args=['64','1024','128','24'],verify=True),dict(kind='stream',id='native128',args=['128','1000','128','24'],verify=True),dict(kind='means',id='DTL50',args=['50','100','balanced','roots','4','1','0','.01','67108864','4096','1']),dict(kind='means',id='DTLX50',args=['50','100','balanced','roots','4','1','.3','.01','67108864','4096','1']),dict(kind='means',id='DTLX128-NNI',args=['128','256','balanced','nni','16','1','.3','.01','67108864','4096','1']),dict(kind='means',id='DTLX1000-NNI',args=['1000','1000','balanced','nni','8','1','.3','.01','268435456','16384','1'])]
calibration=[]
if o.epoch!='v1':
    pilot=f.read(BASE/'probe-v1/attempts.json')
    for cell in cells:
        if cell['kind']!='means':continue
        seconds=statistics.median(r['result']['seconds'] for r in pilot if r['cell']==cell['id'] and r['variant']=='baseline' and not r['warmup'])
        passes=min(1000,max(1,math.ceil(.4/seconds)));cell['args'][5]=str(passes)
        calibration.append(dict(cell=cell['id'],baseline_only_median_seconds=seconds,passes=passes))
f.dump(OUT/'protocol.json',dict(cells=cells,variants=o.variants,host=f.host(),warmup=1,repeats=3,ceiling=180,baseline_only_calibration=calibration,timing_enabled='Fixed-work counters and checksum included on both sides; separate from whole-inference primary timing.'))
for cell in cells:
    for repeat in range(4):
        variants=o.variants[repeat%len(o.variants):]+o.variants[:repeat%len(o.variants)]
        for variant in variants:
            args=cell['args']+([str(int(repeat==0))] if cell['kind']=='stream' else [])
            command=[str(OUT/(cell['kind']+'-'+variant)),*args]
            run=OUT/'runs'/f'{cell["id"]}-{repeat}-{variant}'
            row=dict(cell=cell['id'],variant=variant,repeat=repeat,warmup=repeat==0,command=command,status='running');rows.append(row);f.dump(OUT/'attempts.json',rows)
            row['measurement']=f.execute(command,run,time.perf_counter()+180);row['status']=row['measurement']['status']
            if row['status']=='success':
                row['result']=json.loads((run/'stdout.log').read_text())
                row['signature']={k:row['result'][k] for k in ['hash','checked_values'] if k in row['result']} if cell['kind']=='stream' else {'scores':row['result']['scores']}
            row['inventory']=f.inventory(run);f.dump(OUT/'attempts.json',rows)
            print(cell['id'],repeat,variant,row['status'],flush=True)
pairs=[]
for row in rows:
    if row['variant']=='baseline':continue
    before=next(r for r in rows if r['cell']==row['cell'] and r['repeat']==row['repeat'] and r['variant']=='baseline')
    pairs.append(dict(cell=row['cell'],variant=row['variant'],repeat=row['repeat'],warmup=row['warmup'],exact='signature' in before and row.get('signature')==before['signature'],wall_ratio=row['measurement']['wall_seconds']/before['measurement']['wall_seconds'],rss_ratio=row['measurement']['process_peak_rss_bytes']/before['measurement']['process_peak_rss_bytes']))
f.dump(OUT/'pairs.json',pairs);f.dump(OUT/'summary.json',dict(planned=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),pairs=len(pairs),exact=sum(p['exact'] for p in pairs)))
assert all(row['status']=='success' for row in rows),'Failed probe preserved'
assert all(p['exact'] for p in pairs),'Probe transcript mismatch preserved'
