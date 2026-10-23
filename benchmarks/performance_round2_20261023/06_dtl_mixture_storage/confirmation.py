#!/usr/bin/env python3
"""Independent duration-controlled confirmation; invoke through run_serial.py."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import os
import statistics
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
first = json.loads((OUT / 'first-summary.json').read_text())
assert first['failed_or_timed_out_processes'] == 0
assert all(c['successful_pairs'] == 7 and c['equivalent'] for c in first['cells'])
hashes = json.loads((OUT / 'first-hashes.json').read_text())
for name, expected in hashes.items():
    path = ROOT / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'first-series file changed: ' + name
drivers = {mode: OUT / 'build' / (mode + '-driver') for mode in ['baseline', 'candidate']}
multipliers = {cell['cell']: max(1, math.ceil(1.0 / cell['baseline']['kernel_seconds'])) for cell in first['cells']}
manifest = dict(duration_rule='max(1,ceil(1.0 / first.baseline.median_kernel_seconds))',
    target_baseline_kernel_seconds=1.0, multipliers=multipliers, first_series_hashes=hashes,
    confirmation_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(OUT / 'confirmation-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
raw = []
summary = []
for cell, multiplier in multipliers.items():
    rows = []
    for rep in range(-1, 7):
        for mode in (['baseline', 'candidate'] if rep % 2 == 0 else ['candidate', 'baseline']):
            cmd = [str(drivers[mode]), 'time', cell, str(multiplier)]
            start = time.perf_counter()
            row = dict(command=cmd, cell=cell, mode=mode, rep=rep, warmup=rep == -1,
                multiplier=multiplier, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
                row.update(status='success' if p.returncode == 0 else 'failed', exit_code=p.returncode,
                           stdout=p.stdout, stderr=p.stderr)
                if p.returncode == 0:
                    row.update(json.loads(p.stdout))
            except subprocess.TimeoutExpired as e:
                row.update(status='timeout', exit_code=None, stdout=str(e.stdout or ''), stderr=str(e.stderr or ''))
            row['process_wall_seconds'] = time.perf_counter() - start
            raw.append(row)
            rows.append(row)
            (OUT / 'confirmation-raw.json').write_text(json.dumps(raw, indent=2) + '\n')
    ratios = []
    equivalent = True
    for rep in range(7):
        pair = {r['mode']: r for r in rows if r['rep'] == rep}
        if all(r['status'] == 'success' for r in pair.values()):
            equivalent &= pair['baseline']['hash'] == pair['candidate']['hash']
            ratios.append(pair['candidate']['kernel_seconds'] / pair['baseline']['kernel_seconds'])
    result = dict(cell=cell, multiplier=multiplier, expected_pairs=7, successful_pairs=len(ratios),
        equivalent=equivalent, paired_kernel_ratios=ratios,
        median_paired_kernel_ratio=statistics.median(ratios) if ratios else None)
    for mode in drivers:
        samples = [r for r in rows if r['rep'] >= 0 and r['mode'] == mode and r['status'] == 'success']
        result[mode] = {key: statistics.median(r[key] for r in samples) if samples else None for key in
            ['kernel_seconds', 'setup_seconds', 'kernel_cpu_seconds', 'setup_cpu_seconds', 'cpu_seconds', 'peak_rss_bytes', 'process_wall_seconds']}
    summary.append(result)
    (OUT / 'confirmation-results.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(result), flush=True)
(OUT / 'confirmation-summary.json').write_text(json.dumps(dict(expected_measured_cells=7,
    expected_measured_pairs=49, expected_timing_processes=112,
    failed_or_timed_out_processes=sum(r['status'] != 'success' for r in raw), cells=summary), indent=2) + '\n')
