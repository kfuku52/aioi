"""Fixed model/context preparation panel for the versioned matched control."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f


def signature(result):return {k:v for k,v in result.items() if k!='seconds'}


def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py'
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--artifacts',type=Path,required=True);p.add_argument('--directory',type=Path,required=True)
    a=p.parse_args();artifacts=a.artifacts.resolve();out=a.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    models=['JC','HKY+G4+I','GTR+G4+I','LG','WAG','LG+G4+I','WAG+G8+I']
    cells=[dict(id=m,kind='substitution',args=[m,'5000','timed']) for m in models]
    cells += [dict(id=m+'-cold',kind='substitution',args=[m,'1','timed']) for m in ['LG','WAG']]
    cells += [dict(id='zero-'+str(n),kind='zero_transfer',args=[str(n),'50']) for n in [4,64,1000]]
    scripts={str(p):f.sha(p) for p in [Path(__file__),HERE/'substitution.cpp',HERE/'zero_transfer.cpp']}
    protocol=dict(host=f.host(),cells=cells,warmup_pairs=1,measured_pairs=7,
        order='AB/BA alternating, initial order alternates by cell',timeout_seconds=120,
        control=f.read(artifacts/'receipt.json')['control'],scripts=scripts,
        scope='Fixed performance-only preparations; no additional accuracy cohort')
    f.dump(out/'protocol.json',protocol)
    audits=[]
    for cell in cells:
        if cell['id'].endswith('-cold'):continue
        runs={}
        for variant in ['baseline','candidate']:
            binary=artifacts/(variant+'-'+cell['kind']);folder=out/'audits'/(cell['id']+'-'+variant)
            bits=out/(cell['id']+'-'+variant+'.bits')
            args=([cell['args'][0],'48','audit',str(bits)] if cell['kind']=='substitution'
                  else [cell['args'][0],'2',str(bits)])
            measurement=f.execute([str(binary),*args],folder,time.perf_counter()+120)
            assert measurement['status']=='success' and measurement['finished_before_deadline'], measurement
            result=f.read(folder/'stdout.log')
            assert bits.stat().st_size==8*result['values']
            runs[variant]=dict(result=result,transcript_sha256=f.sha(bits),bytes=bits.stat().st_size,measurement=measurement)
        exact=runs['baseline']['transcript_sha256']==runs['candidate']['transcript_sha256']
        audits.append(dict(cell=cell['id'],runs=runs,exact=exact));f.dump(out/'audits.json',audits)
    assert all(r['exact'] for r in audits), 'Full model/context bit transcripts differ'
    rows=[];pairs=[]
    for i,cell in enumerate(cells):
        for repeat in range(8):
            for variant in (['baseline','candidate'] if (i+repeat)%2==0 else ['candidate','baseline']):
                rows.append(dict(cell=cell['id'],variant=variant,repeat=repeat,warmup=repeat==0,status='not-run'))
    f.dump(out/'attempts.json',rows)
    for i,cell in enumerate(cells):
        for repeat in range(8):
            chosen=[r for r in rows if r['cell']==cell['id'] and r['repeat']==repeat]
            for row in chosen:
                binary=artifacts/(row['variant']+'-'+cell['kind']);folder=out/'runs'/f'{i:02d}-{repeat}-{row["variant"]}'
                row['command']=[str(binary),*cell['args']]
                try:
                    row['measurement']=f.execute(row['command'],folder,time.perf_counter()+120)
                    row['status']=row['measurement']['status']
                    if row['status']=='success' and not row['measurement']['finished_before_deadline']:row['status']='late-output'
                    if row['status']=='success':row['result']=f.read(folder/'stdout.log')
                except Exception as error:row.update(status='failed',error=repr(error))
                f.dump(out/'attempts.json',rows)
            by={r['variant']:r for r in chosen}
            exact=all(r['status']=='success' for r in chosen) and signature(by['baseline']['result'])==signature(by['candidate']['result'])
            pair=dict(cell=cell['id'],repeat=repeat,warmup=repeat==0,exact=exact,statuses={v:r['status'] for v,r in by.items()})
            if exact:
                pair['inner_wall_ratio']=by['candidate']['result']['seconds']/by['baseline']['result']['seconds']
                for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                    old,new=[by[v]['measurement'][field] for v in ['baseline','candidate']]
                    pair[field+'_ratio']=new/old if old and new else None
            pairs.append(pair);f.dump(out/'pairs.json',pairs);print(json.dumps(pair),flush=True)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
    for cell in cells:
        chosen=[r for r in pairs if r['cell']==cell['id'] and not r['warmup']]
        result=dict(planned_pairs=7,exact_pairs=sum(r['exact'] for r in chosen))
        if all(r['exact'] for r in chosen):
            for field in ['inner_wall_ratio','wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
                values=[r[field] for r in chosen]
                result[field]=statistics.median(values) if all(x is not None for x in values) else None
        summary['cells'][cell['id']]=result
    f.dump(out/'summary.json',summary)
    assert all(r['exact'] for r in pairs), 'Incomplete or unequal rows retained'
    assert all(f.sha(Path(p))==digest for p,digest in scripts.items()), 'Measurement source changed'


if __name__=='__main__':main()
