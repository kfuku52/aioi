#!/usr/bin/env python3
"""Run every registered pair; do not silently drop failed or unequal runs."""
from pathlib import Path
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/04_transition_storage'
BUILD=OUT/'build'
REG=ROOT/'docs/performance_round2_20261023/04_transition_storage/registration.json'
registration=json.loads(REG.read_text())
series=sys.argv[1] if len(sys.argv)>1 else 'first'
folder=OUT/('measure-'+series)
folder.mkdir(exist_ok=False)
manifest=json.loads((OUT/'binary-manifest.json').read_text())
raw=[]
pairs=[]
for cell in registration['cells']:
    for repeat in range(-1,7):
        group=[]
        for variant in (['baseline','candidate'] if repeat%2==0 else ['candidate','baseline']):
            binary=BUILD/(variant+'-driver')
            command=[str(binary),cell['mode'],cell['datatype'],str(cell['taxa']),str(cell['sites']),str(cell['iterations']),cell['edits'],cell['name']]
            started=time.perf_counter()
            process=subprocess.run(command,text=True,capture_output=True)
            wall=time.perf_counter()-started
            prefix=folder/(cell['name']+'-'+str(repeat)+'-'+variant)
            prefix.with_suffix('.stdout').write_text(process.stdout)
            prefix.with_suffix('.stderr').write_text(process.stderr)
            row=dict(cell=cell['name'],repetition=repeat,warmup=repeat<0,variant=variant,command=command,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),registration_sha256=hashlib.sha256(REG.read_bytes()).hexdigest(),source_manifest=manifest,exit_code=process.returncode,process_wall_seconds=wall)
            try:row['metrics']=json.loads(process.stdout)
            except Exception:row['metrics']=None
            raw.append(row)
            group.append(row)
            (folder/'raw.json').write_text(json.dumps(raw,indent=2)+'\n')
        a=next(x for x in group if x['variant']=='baseline')
        b=next(x for x in group if x['variant']=='candidate')
        valid=all(x['exit_code']==0 and x['metrics'] for x in group)
        exact=valid and all(a['metrics'][key]==b['metrics'][key] for key in ['digest','matrix_updates'])
        pair=dict(cell=cell['name'],repetition=repeat,warmup=repeat<0,valid=bool(valid),exact=bool(exact))
        if valid:
            primary='native_prepare_seconds' if cell['mode']=='native' else 'sequence_evaluate_seconds'
            for key in [primary,'public_call_seconds','cpu_seconds','peak_rss_bytes']:
                pair[key+'_ratio']=b['metrics'][key]/a['metrics'][key]
            pair['primary_seconds_ratio']=pair[primary+'_ratio']
            pair['process_wall_seconds_ratio']=b['process_wall_seconds']/a['process_wall_seconds']
            pair['allocations_saved']=a['metrics']['cpp_allocations']-b['metrics']['cpp_allocations']
            updates=a['metrics']['matrix_updates']
            pair['allocations_saved_per_matrix_update']=pair['allocations_saved']/updates if updates else None
        pairs.append(pair)
        (folder/'pairs.json').write_text(json.dumps(pairs,indent=2)+'\n')
        print(cell['name'],repeat,'exact',exact,'ratio',pair.get('primary_seconds_ratio'),'saved/update',pair.get('allocations_saved_per_matrix_update'),flush=True)
summary=[]
for cell in registration['cells']:
    planned=[p for p in pairs if p['cell']==cell['name'] and not p['warmup']]
    valid=[p for p in planned if p['valid']]
    record=dict(cell=cell['name'],planned_pairs=7,valid_pairs=len(valid),exact_pairs=sum(p['exact'] for p in planned))
    if valid:
        for key in ['primary_seconds','public_call_seconds','cpu_seconds','peak_rss_bytes','process_wall_seconds']:
            record['median_paired_'+key+'_ratio']=statistics.median(p[key+'_ratio'] for p in valid)
        record['median_allocations_saved_per_matrix_update']=statistics.median(p['allocations_saved_per_matrix_update'] for p in valid)
        record['faster_pairs']=sum(p['primary_seconds_ratio']<1 for p in valid)
    summary.append(record)
result=dict(series=series,planned_processes=128,processes=len(raw),failures=sum(x['exit_code']!=0 for x in raw),cells=summary)
(folder/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
