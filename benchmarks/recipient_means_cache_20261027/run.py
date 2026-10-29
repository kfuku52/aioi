"""Measure transfer-summary reuse with fixed work and all attempted slots."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as f

CELLS = [
    dict(id='DTL-s8-g16-roots', args=['8','16','balanced','roots','16','8','0','.01','67108864','4096']),
    dict(id='DTL-s32-g64-roots', args=['32','64','balanced','roots','32','4','0','.01','67108864','4096']),
    dict(id='DTL-s50-g100-roots', args=['50','100','balanced','roots','32','2','0','.01','67108864','4096']),
    dict(id='DTL-s128-g128-roots', args=['128','128','balanced','roots','32','2','0','.01','67108864','4096']),
    dict(id='DTL-s64-g128-comb-nni', args=['64','128','comb','nni','32','2','0','.01','67108864','4096']),
    dict(id='DTL-s1000-g1000-roots', args=['1000','1000','balanced','roots','4','1','0','.01','67108864','4096']),
    dict(id='DTL-s32-g64-spr', args=['32','64','balanced','spr','32','4','0','.01','67108864','4096']),
    dict(id='DTL-s128-g128-small-cache', args=['128','128','balanced','nni','32','2','0','.01','262144','128']),
    dict(id='DTLX-s50-g100-roots', args=['50','100','balanced','roots','16','2','.3','.01','67108864','4096']),
    dict(id='DL-s50-g100-roots', args=['50','100','balanced','roots','32','2','0','0','67108864','4096'])]

def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py'
    p=argparse.ArgumentParser()
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--profile', action='store_true')
    p.add_argument('--repeats', type=int, default=7)
    o=p.parse_args()
    out=o.directory.resolve();out.mkdir(parents=True, exist_ok=False)
    cells=CELLS if o.profile else json.loads((HERE/'workloads.json').read_text())['cells']
    binaries={v:ROOT/('build-recipient-means-'+v+'-20261027/recipient_means_driver')
        for v in (['baseline'] if o.profile else ['baseline','candidate'])}
    protocol=dict(cells=cells, warmups=0 if o.profile else 1, measured_pairs=o.repeats,
        host=f.host(), engines={v:f.engine(b) for v,b in binaries.items()}, profile=o.profile,
        source_manifests={v:{name:f.sha(ROOT/'benchmarks/results/recipient-means-cache-20261027'/(v+'-source')/name)
            for name in ['include/aioi/reconciliation.hpp','src/reconciliation/undated.cpp']} for v in binaries},
        scripts={str(q):f.sha(q) for q in [Path(__file__),HERE/'driver.cpp',HERE/'workloads.json'] if q.exists()},
        scope='Synthetic fixed positive-transfer reconciliation; no eta optimizer or cache lookup change',
        timeout_seconds=120,
        preregistered_gates=dict(exact_scores=True, primary_DTL_geomean_max_ratio=.97,
            no_primary_cell_above=1.05, confirm_in_fresh_series=True, cli_no_material_regression=True),
        background='Shared host; unrelated long-running 1-CPU 1000-species/10000-gene inference preserved; same serial workload locks as DTLX study')
    f.dump(out/'protocol.json',protocol)
    rows=[];pairs=[]
    for i,cell in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            variants=list(binaries) if (i+rep)%2==0 else list(reversed(binaries))
            for v in variants:
                rows.append(dict(cell=cell['id'],variant=v,repeat=rep,warmup=not o.profile and rep==0,status='not-run'))
    f.dump(out/'attempts.json',rows)
    for i,cell in enumerate(cells):
        for rep in range(1 if o.profile else o.repeats+1):
            selected=[r for r in rows if r['cell']==cell['id'] and r['repeat']==rep]
            for row in selected:
                folder=out/'runs'/f'{i:02d}-{rep}-{row["variant"]}'
                command=[str(binaries[row['variant']])]+cell['args']+['1' if o.profile else '0']
                row.update(status='running',command=command);f.dump(out/'attempts.json',rows)
                try:
                    row['measurement']=f.execute(command,folder,time.perf_counter()+120)
                    row['status']=row['measurement']['status'];row['inventory']=f.inventory(folder)
                    if row['status']=='success':
                        row['result']=json.loads((folder/'stdout.log').read_text())
                        if not all(math.isfinite(x) for x in row['result']['scores']):
                            row.update(status='failed',error='Nonfinite score')
                except Exception as e:
                    row.update(status='failed',error=repr(e))
                f.dump(out/'attempts.json',rows)
            if not o.profile:
                by={r['variant']:r for r in selected}
                pair=dict(cell=cell['id'],repeat=rep,warmup=rep==0,statuses={v:r['status'] for v,r in by.items()})
                pair['exact']=all(r['status']=='success' for r in selected) and by['baseline']['result']['scores']==by['candidate']['result']['scores']
                if pair['exact']:
                    pair['inner_ratio']=by['candidate']['result']['seconds']/by['baseline']['result']['seconds']
                    pair['work_equal']=all(by['candidate']['result']['cache'][k]==by['baseline']['result']['cache'][k]
                        for k in ['joins','subtree_hits','raw_hits','clears','entries','lru_evictions'])
                    for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                        a,b=[by[v]['measurement'][field] for v in ['baseline','candidate']]
                        pair[field+'_ratio']=b/a if a and b else None
                pairs.append(pair);f.dump(out/'pairs.json',pairs)
                print(json.dumps(pair),flush=True)
    summary=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),cells={})
    for cell in cells:
        chosen=[r for r in pairs if r['cell']==cell['id'] and not r['warmup']]
        result=dict(pairs=len(chosen),exact=sum(r['exact'] for r in chosen),work_equal=sum(r.get('work_equal',False) for r in chosen))
        if chosen and all(r['exact'] for r in chosen):
            for field in ['inner_ratio','wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
                values=[r[field] for r in chosen if r[field] is not None]
                result[field]=statistics.median(values) if values else None
            for v in binaries:
                rr=[r for r in rows if r['cell']==cell['id'] and r['variant']==v and not r['warmup'] and r['status']=='success']
                result[v]={field:statistics.median(r['measurement'][field] for r in rr)
                    for field in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']}
                result[v]['working_bytes']=max(r['result']['working_bytes'] for r in rr)
        summary['cells'][cell['id']]=result
    f.dump(out/'summary.json',summary)
    if o.profile:
        for cell in cells:
            row=next(r for r in rows if r['cell']==cell['id'])
            print(cell['id'],row['status'],row.get('result',{}).get('seconds'),flush=True)
    assert all(r['status']=='success' for r in rows),'Incomplete rows retained'
    assert all(r['exact'] for r in pairs),'Unequal rows retained'
    assert all(f.engine(b)==protocol['engines'][v] for v,b in binaries.items())
    assert all(f.sha(Path(q))==h for q,h in protocol['scripts'].items())

if __name__=='__main__':main()
