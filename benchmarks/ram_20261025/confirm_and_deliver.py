#!/usr/bin/env python3
"""Keep the confirmation series and successful delivery under one shared lock."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
def main():
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    if not (OUT/'before/aioi').is_file():
        baseline=subprocess.run([sys.executable,str(HERE/'build_baseline.py')])
        if baseline.returncode:raise SystemExit(baseline.returncode)
    flags=[]
    if '--resume-native' in sys.argv:
        receipt=json.loads((OUT/'native-preflight-complete.json').read_text())
        assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in receipt['files'].items())
        assert all(row['exit_code']==0 for row in receipt['commands']) and len(receipt['commands'])==3
        flags=['--probes-only']
    build=subprocess.run([sys.executable,str(HERE/'build.py'),*flags])
    if build.returncode:raise SystemExit(build.returncode)
    result=subprocess.run([sys.executable,str(HERE/'measure.py'),'--before',str(OUT/'before/ram_probe_v2'),
                           '--after',str(OUT/'after/ram_probe_v2'),'--directory',str(OUT/'paired-v2')])
    if result.returncode:raise SystemExit(result.returncode)
    summary=json.loads((OUT/'paired-v2/summary.json').read_text())
    assert len(summary)==18
    for row in summary:
        assert all(s==dict(success=5,partial=0,failed=0,timeout=0) for s in row['statuses'].values())
        assert row['exact_stdout_pairs']==5
        cpu=row['user_seconds']
        if cpu['baseline'] and cpu['baseline']>=.2:
            assert cpu['candidate']<=1.10*cpu['baseline'],('Resolve CPU regression before delivery',row)
    for index,minimum in ((6,.80),(7,.80),(10,.15),(12,.20),(16,.50),(17,.50)):
        assert summary[index]['peak_rss_bytes']['relative_change']<=-minimum
    (OUT/'selection-ready.json').write_text(json.dumps(dict(status='confirmed',adopted_proposals=[4,6,9,11],
        rejected_measured_proposals=[2],all14_original_cells_retained=True,all90_measured_pairs_exact=True,
        runtime_gate='No>10% median CPU regression for cells with>=0.2s baseline CPU; shorter cells remain timer-limited.'),indent=2)+'\n')
    if '--measure-only' not in sys.argv:
        raise SystemExit(subprocess.run([sys.executable,str(HERE/'delivery.py')]).returncode)
if __name__=='__main__':main()
