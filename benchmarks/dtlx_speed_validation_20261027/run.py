"""Serial paired fixed-work DTLX measurements with exact result/work checks."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

CELLS=[
    dict(id='s8-g16-profile',args=['8','16','balanced','roots','8','16','profile','128','64']),
    dict(id='s32-g64-profile',args=['32','64','balanced','roots','4','2','profile','128','64']),
    dict(id='s50-g100-profile',args=['50','100','balanced','roots','2','2','profile','128','64']),
    dict(id='s128-g128-profile',args=['128','128','balanced','roots','2','1','profile','128','64']),
    dict(id='s32-g64-roots',args=['32','64','balanced','roots','16','8','.3','128','64']),
    dict(id='s64-g128-comb-nni',args=['64','128','comb','nni','16','2','.3','128','64']),
    dict(id='s1000-g1000-roots',args=['1000','1000','balanced','roots','2','1','.3','128','64']),
    dict(id='s32-g64-zero',args=['32','64','balanced','roots','16','8','0','128','64'])]

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path)
    p.add_argument('--directory',type=Path,required=True);p.add_argument('--repeats',type=int,default=7)
    p.add_argument('--profile',action='store_true');o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    cells=CELLS if o.profile else json.loads(Path(__file__).with_name('workloads.json').read_text())['cells']
    binaries={'baseline':ROOT/'build-dtlx-speed-baseline-20261027/dtlx_speed_driver'}
    if o.candidate: binaries['candidate']=o.candidate.resolve()
    protocol=dict(cells=cells,repeats=o.repeats,warmups=0 if o.profile else 1,profile=o.profile,host=f.host(),
        engines={v:f.engine(b) for v,b in binaries.items()},scripts={str(Path(__file__)):f.sha(Path(__file__))},
        timeout_seconds=120,scope='Fixed reconciliation work, not complete inference',
        gates=dict(exact=['scores','evaluations','cache'],kernel_geomean_max_ratio=.95,
                   cli_geomean_max_ratio=.97,per_cell_max_ratio=1.05,rss_max_ratio=1.10))
    f.dump(out/'protocol.json',protocol)
    rows=[];pairs=[]
    for i,cell in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            variants=list(binaries) if (i+rep)%2==0 else list(reversed(binaries))
            for variant in variants:
                rows.append(dict(cell=cell['id'],variant=variant,repeat=rep,warmup=not o.profile and rep==0,status='not-run'))
    f.dump(out/'attempts.json',rows)
    for i,cell in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            chosen=[r for r in rows if r['cell']==cell['id'] and r['repeat']==rep]
            for row in chosen:
                folder=out/'runs'/f'{i:02d}-{rep}-{row["variant"]}'
                command=[str(binaries[row['variant']])]+cell['args']+['1' if o.profile else '0']
                row.update(command=command,status='running');f.dump(out/'attempts.json',rows)
                try:
                    row['measurement']=f.execute(command,folder,time.perf_counter()+120)
                    row['status']=row['measurement']['status']
                    if row['status']=='success': row['result']=json.loads((folder/'stdout.log').read_text())
                except Exception as error: row.update(status='failed',error=repr(error))
                f.dump(out/'attempts.json',rows)
            if 'candidate' in binaries:
                by={r['variant']:r for r in chosen}
                pair=dict(cell=cell['id'],repeat=rep,warmup=rep==0,statuses={k:r['status'] for k,r in by.items()})
                pair['exact']=all(r['status']=='success' for r in chosen) and all(
                    by['baseline']['result'][k]==by['candidate']['result'][k] for k in ['scores','evaluations','cache'])
                if pair['exact']:
                    pair['inner_ratio']=by['candidate']['result']['seconds']/by['baseline']['result']['seconds']
                    for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                        a,b=[by[v]['measurement'][field] for v in ['baseline','candidate']]
                        pair[field+'_ratio']=b/a if a and b else None
                pairs.append(pair);f.dump(out/'pairs.json',pairs)
                print(json.dumps(pair),flush=True)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
    for cell in cells:
        chosen=[r for r in pairs if r['cell']==cell['id'] and not r['warmup']]
        summary['cells'][cell['id']]=dict(pairs=len(chosen),exact=sum(r['exact'] for r in chosen))
        if chosen and all(r['exact'] for r in chosen):
            for field in ['inner_ratio','wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
                values=[r[field] for r in chosen if r[field] is not None]
                summary['cells'][cell['id']][field]=statistics.median(values) if values else None
    f.dump(out/'summary.json',summary)
    assert all(r['status']=='success' for r in rows),'Incomplete rows retained'
    assert all(r['exact'] for r in pairs),'Unequal rows retained'
    assert all(f.sha(Path(path))==digest for path,digest in protocol['scripts'].items())
    assert all(f.engine(b)==protocol['engines'][v] for v,b in binaries.items())

if __name__=='__main__':main()
