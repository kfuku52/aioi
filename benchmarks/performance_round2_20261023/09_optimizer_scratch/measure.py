#!/usr/bin/env python3
"""Run registered pairs without removing failures from the denominator."""
from pathlib import Path
import datetime,hashlib,json,os,statistics,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BUILD=OUT/'build'
REG=ROOT/'docs/performance_round2_20261023/09_optimizer_scratch/registration.json'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
series=sys.argv[1] if len(sys.argv)>1 else 'first';folder=OUT/('measure-'+series);folder.mkdir(exist_ok=False)
registration=json.loads(REG.read_text());manifest=json.loads((BUILD/'manifest.json').read_text())
raw=[];pairs=[];probes={}
for cell in registration['cells']:
    probes[cell['name']]={}
    for variant in ['baseline','candidate']:
        binary=BUILD/(variant+'-probe');command=[str(binary),cell['function'],str(cell['dimensions']),str(cell['repeats']),str(cell['iterations']),cell['name']]
        p=subprocess.run(command,text=True,capture_output=True)
        prefix=folder/(cell['name']+'-probe-'+variant);prefix.with_suffix('.stdout').write_text(p.stdout);prefix.with_suffix('.stderr').write_text(p.stderr)
        row=dict(phase='untimed_allocation_probe',cell=cell['name'],variant=variant,command=command,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),exit_code=p.returncode)
        try: row['metrics']=json.loads(p.stdout)
        except Exception: row['metrics']=None
        probes[cell['name']][variant]=row
        (folder/'allocation-probes.json').write_text(json.dumps(probes,indent=2)+'\n')
    for repeat in range(-1,7):
        group=[]
        for variant in (['baseline','candidate'] if repeat%2==0 else ['candidate','baseline']):
            binary=BUILD/variant;command=[str(binary),cell['function'],str(cell['dimensions']),str(cell['repeats']),str(cell['iterations']),cell['name']]
            started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat();start=time.perf_counter();p=subprocess.run(command,text=True,capture_output=True);wall=time.perf_counter()-start
            prefix=folder/(cell['name']+'-'+str(repeat)+'-'+variant);prefix.with_suffix('.stdout').write_text(p.stdout);prefix.with_suffix('.stderr').write_text(p.stderr)
            row=dict(started_utc=started_utc,phase='uninstrumented_timing',cell=cell['name'],repetition=repeat,warmup=repeat<0,variant=variant,command=command,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),registration_sha256=hashlib.sha256(REG.read_bytes()).hexdigest(),source_manifest=manifest,exit_code=p.returncode,process_wall_seconds=wall)
            try: row['metrics']=json.loads(p.stdout)
            except Exception: row['metrics']=None
            raw.append(row);group.append(row);(folder/'raw.json').write_text(json.dumps(raw,indent=2)+'\n')
        a=next(x for x in group if x['variant']=='baseline');b=next(x for x in group if x['variant']=='candidate')
        valid=all(x['exit_code']==0 and x['metrics'] for x in group)
        pa=probes[cell['name']]['baseline'];pb=probes[cell['name']]['candidate']
        probe_valid=all(x['exit_code']==0 and x['metrics'] for x in [pa,pb])
        exact=valid and probe_valid and all(a['metrics'][k]==b['metrics'][k]==pa['metrics'][k]==pb['metrics'][k] for k in ['digest','optimizer_calls','evaluation_calls','analytic_calls'])
        pair=dict(cell=cell['name'],repetition=repeat,warmup=repeat<0,valid=bool(valid),exact=bool(exact))
        if valid:
            for key in ['optimizer_wall_seconds','cpu_seconds','peak_rss_bytes']: pair[key+'_ratio']=b['metrics'][key]/a['metrics'][key]
            pair['process_wall_seconds_ratio']=b['process_wall_seconds']/a['process_wall_seconds']
            pair['allocations_saved']=pa['metrics']['cpp_allocations']-pb['metrics']['cpp_allocations'] if probe_valid else None
            pair['allocations_saved_per_optimizer_call']=pair['allocations_saved']/cell['repeats'] if probe_valid else None
        pairs.append(pair);(folder/'pairs.json').write_text(json.dumps(pairs,indent=2)+'\n')
        print(cell['name'],repeat,'exact',exact,'wall_ratio',pair.get('optimizer_wall_seconds_ratio'),'allocations_saved/call',pair.get('allocations_saved_per_optimizer_call'),flush=True)
summary=[]
for cell in registration['cells']:
    planned=[p for p in pairs if p['cell']==cell['name'] and not p['warmup']];valid=[p for p in planned if p['valid']]
    record=dict(cell=cell['name'],planned_pairs=7,valid_pairs=len(valid),exact_pairs=sum(p['exact'] for p in planned))
    if valid:
        for key in ['optimizer_wall_seconds','cpu_seconds','peak_rss_bytes','process_wall_seconds']: record['median_paired_'+key+'_ratio']=statistics.median(p[key+'_ratio'] for p in valid)
        allocation_values=[p['allocations_saved_per_optimizer_call'] for p in valid if p['allocations_saved_per_optimizer_call'] is not None]
        record['median_allocations_saved_per_optimizer_call']=statistics.median(allocation_values) if allocation_values else None
        record['faster_pairs']=sum(p['optimizer_wall_seconds_ratio']<1 for p in valid)
    summary.append(record)
result=dict(allocation_probe_count=sum(len(x) for x in probes.values()),allocation_probe_failures=sum(x['exit_code']!=0 for group in probes.values() for x in group.values()),series=series,planned_processes=len(registration['cells'])*16,actual_processes=len(raw),failures=sum(x['exit_code']!=0 for x in raw),cells=summary)
(folder/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
