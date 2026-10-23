#!/usr/bin/env python3
"""Run correctness or complete serialized alternating production-kernel series."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import platform
import statistics
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py, without nested locking.'
p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');p.add_argument('--sanitizers',action='store_true');p.add_argument('--series',type=int,choices=[2]);p.add_argument('--duration-scale',type=int,default=5);args=p.parse_args();assert args.duration_scale==5
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
build=OUT/('sanitizer-build' if args.sanitizers else 'build')
if args.verify:
    command=[str(build/'verify'),'--verify'];start=time.perf_counter()
    result=subprocess.run(command,text=True,capture_output=True)
    record={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':command,'returncode':result.returncode,'process_wall_s':time.perf_counter()-start,'stdout':result.stdout,'stderr':result.stderr,'binary_sha256':sha(build/'verify'),'build_manifest_sha256':sha(build/'manifest.json')}
    (OUT/('sanitizer-verification.json' if args.sanitizers else 'verification.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))
    raise SystemExit(result.returncode)
assert args.series and not args.sanitizers
verification=json.loads((OUT/'verification.json').read_text())
assert verification['returncode']==0 and verification['build_manifest_sha256']==sha(build/'manifest.json'), 'Verify the current build before timing.'
folder=OUT/f'series-{args.series}';folder.mkdir(exist_ok=True)
assert not (folder/'samples.jsonl').exists(),'Preserve prior series; do not overwrite.'
manifest=json.loads((build/'manifest.json').read_text())
for path,digest in manifest['hashes'].items(): assert sha(ROOT/path)==digest, f'Changed source or binary: {path}'
metadata={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seed':2026102305,'target_kernel_seconds':0.10*args.duration_scale,'duration_scale':args.duration_scale,'confirmation_script_sha256':sha(Path(__file__)),'platform':platform.platform(),'maxrss_units':'bytes' if platform.system()=='Darwin' else 'KiB','shared_host':True,'warmup_pairs':1,'measured_pairs':7,'build_manifest_sha256':sha(build/'manifest.json'),'hashes':manifest['hashes'],'command':['python3',str(ROOT/'benchmarks/performance_round2_20261023/run_serial.py'),'python3',str(Path(__file__)),'--series',str(args.series),'--duration-scale',str(args.duration_scale)]}
(folder/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
samples=[]
def sample(version,shape,tips,desc,loops,stage,repeat):
    command=[str(build/version),'--bench',shape,str(tips),str(int(desc)),str(loops)]
    start=time.perf_counter();result=subprocess.run(command,text=True,capture_output=True)
    record={'version':version,'shape':shape,'tips':tips,'descendants':desc,'loops':loops,'stage':stage,'repeat':repeat,'command':command,'returncode':result.returncode,'process_wall_s':time.perf_counter()-start,'stdout':result.stdout,'stderr':result.stderr,'binary_sha256':sha(build/version)}
    if result.returncode==0:
        try: record.update(json.loads(result.stdout))
        except Exception as exc: record['parse_error']=str(exc)
    with (folder/'samples.jsonl').open('a') as stream:stream.write(json.dumps(record)+'\n')
    samples.append(record)
    assert result.returncode==0 and 'kernel_wall_s' in record, record
    return record
calibration={}
if args.series==2: calibration=json.loads((OUT/'series-1/calibration.json').read_text())
summary=[]
for index,(shape,tips,desc) in enumerate((s,t,d) for s in ['balanced','comb'] for t in [1,2,8,50,100,500,1000] for d in [False,True]):
    key=f'{shape}/{tips}/{int(desc)}'
    if args.series==1:
        trial=max(1000,1000000//(2*tips-1));r=sample('baseline',shape,tips,desc,trial,'calibration',-1)
        loops=max(1000,min(100000000,round(trial*0.10/max(1e-8,r['kernel_wall_s']))));calibration[key]=loops
        (folder/'calibration.json').write_text(json.dumps(calibration,indent=2)+'\n')
    else: loops=calibration[key]*args.duration_scale
    baseline=[];candidate=[];ratios=[]
    for repeat in range(-1,7):
        order=['baseline','candidate'] if (repeat+index)%2==0 else ['candidate','baseline']
        pair={version:sample(version,shape,tips,desc,loops,'warmup' if repeat<0 else 'measurement',repeat) for version in order}
        a,b=pair['baseline'],pair['candidate']
        assert a['digest']==b['digest'] and a['working_memory_bytes']==b['working_memory_bytes'], 'Scientific output or retained memory differs.'
        assert a['warm_allocations']==b['warm_allocations']==0, 'Unexpected warmed allocation.'
        if repeat>=0: baseline.append(a);candidate.append(b);ratios.append(b['kernel_wall_s']/a['kernel_wall_s'])
    row={'cell':key,'loops':loops,'median_paired_wall_ratio':statistics.median(ratios),'min_paired_wall_ratio':min(ratios),'max_paired_wall_ratio':max(ratios)}
    for version,records in [('baseline',baseline),('candidate',candidate)]:
        row[version]={field:statistics.median(r[field] for r in records) for field in ['kernel_wall_s','kernel_cpu_s','process_wall_s','process_cpu_s','maxrss_raw','construct_wall_s','construct_allocations','first_wall_s','first_allocations','warm_allocations','working_memory_bytes']}
    summary.append(row);(folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'series':args.series,'cell':key,'paired_wall_ratio':row['median_paired_wall_ratio']}),flush=True)
print(json.dumps({'status':'complete','series':args.series,'cells':len(summary),'samples':len(samples)}))
