#!/usr/bin/env python3
"""Prespecified end-to-end native comparisons on an existing standing input."""
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

def main():
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    out=ROOT/'benchmarks/results/ram-20261025-main-0.1.8/cli-pairs';out.mkdir(exist_ok=False)
    cfg=f.read(ROOT/'benchmarks/ram_20261025/fair_suite.json')
    data=next(d for d in f.datasets(cfg) if d['id']=='inside:dtlx-00-eta0.3-n500')
    binaries={v:ROOT/'benchmarks/results/ram-20261025-main-0.1.8'/p/'aioi' for v,p in (('baseline','before'),('candidate','after'))}
    controls=[(m,'legacy') for m in ('aioi_DL','aioi_DTL','aioi_DTLX')]+[('aioi_DTLX','analytic')]
    f.dump(out/'protocol.json',dict(dataset=data,method_optimizer_controls=controls,warmups=1,repetitions=5,
           config=cfg,engines={v:f.engine(p) for v,p in binaries.items()},host=f.host(),driver_sha256=f.sha(__file__),
           registration='Chosen before measurement: existing first DTLX family,500sites,all three native methods.'))
    rows=[];checks=0
    for method,optimizer in controls:
        for rep in range(-1,5):
            pair={}
            for variant in (('baseline','candidate') if rep%2==0 else ('candidate','baseline')):
                folder=out/f'{method}-{optimizer}-{rep}-{variant}'
                command=f.command(data,method,binaries[variant],cfg,folder)
                if optimizer=='analytic':command+=['--rate-optimizer','analytic']
                row=dict(method=method,rate_optimizer=optimizer,repetition=rep,variant=variant,
                         **f.execute(command,folder,time.perf_counter()+cfg['budget_seconds']))
                rows.append(row);pair[variant]=(row,folder);f.dump(out/'samples.json',rows)
            a,b=(pair[v] for v in ('baseline','candidate'))
            assert a[0]['status']==b[0]['status']=='success', 'Preserve incomplete pairs; no superiority claim'
            records=[f.read(p/'aioi.run.json') for _,p in (a,b)]
            for field in ('model','scores','search','final_reconciliation_log_difference'):
                assert records[0][field]==records[1][field],field
            assert (a[1]/'aioi.gene_tree.nwk').read_bytes()==(b[1]/'aioi.gene_tree.nwk').read_bytes()
            traces=[]
            for _,folder in (a,b):
                events=[json.loads(s) for s in (folder/'aioi.search.jsonl').read_text().splitlines()]
                for event in events:event.pop('software_version',None)
                traces.append(events)
            assert traces[0]==traces[1];checks+=1
        print(method,optimizer,'exact complete pairs',checks,flush=True)
    f.dump(out/'verification.json',dict(status='pass',exact_complete_pairs=checks,excluded_trace_fields=['software_version']))
if __name__=='__main__':main()
