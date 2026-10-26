#!/usr/bin/env python3
"""Compare exact ranking prefixes; no likelihood-policy changes."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py'
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as fair
p = argparse.ArgumentParser()
p.add_argument('--directory', required=True, type=Path)
p.add_argument('--binary', required=True, type=Path)
o = p.parse_args()
o.directory.mkdir(exist_ok=False, parents=True)
binary = o.binary.resolve()
correctness = subprocess.check_output([binary, 'correctness'], text=True)
(o.directory / 'correctness.json').write_text(correctness)
protocol = dict(workloads=[dict(N=n, K=k, score_mode=mode) for n in [100, 1000, 10000, 100000]
                           for k in [4, 24, 32] for mode in [0, 3]], warmups=1, repetitions=7,
                seed=912731, target_seconds=.2, host=fair.host(), engine=fair.engine(binary),
                requirement='Identical checksum. Report every workload including small N, ties, and controls. Compare full ordered selection separately from total inference.')
(o.directory / 'protocol.json').write_text(json.dumps(protocol, indent=2) + '\n')
rows = []
summaries = []
for index, w in enumerate(protocol['workloads']):
    def execute(variant, loops, tag):
        folder=o.directory/'runs'/tag
        r=fair.execute([str(binary),variant,str(w['N']),str(w['K']),str(loops),'912731',str(w['score_mode'])],folder,time.perf_counter()+60)
        if r['status']=='success': r['output']=json.loads((folder/'stdout.log').read_text())
        rows.append(dict(workload=w,variant=variant,loops=loops,**r))
        (o.directory/'attempts.json').write_text(json.dumps(rows,indent=2)+'\n')
        return r
    c=execute('baseline',1,f'{index:02}-calibration')
    assert c['status']=='success'
    loops=max(1,min(100000,int(.2/max(1e-6,c['output']['seconds']))+1))
    ratios=[]
    for rep in range(-1,7):
        pair={v:execute(v,loops,f'{index:02}-{rep}-{v}') for v in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline'])}
        assert all(r['status']=='success' and r['finished_before_deadline'] for r in pair.values()),pair
        assert pair['baseline']['output']['checksum']==pair['candidate']['output']['checksum'],pair
        if rep>=0: ratios.append(pair['candidate']['output']['seconds']/pair['baseline']['output']['seconds'])
    row=dict(workload=w,loops=loops,pairs=len(ratios),ratios=ratios,median_ratio=statistics.median(ratios))
    summaries.append(row)
    (o.directory/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    print(json.dumps(row),flush=True)
