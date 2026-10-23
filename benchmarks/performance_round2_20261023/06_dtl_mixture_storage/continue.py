#!/usr/bin/env python3
"""Root-owned queued continuation: confirmation gates, full audit, actual CLI."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
assert not (OUT / 'continuation-manifest.json').exists(), 'preserve prior continuation before rerunning'
manifest = dict(status='running', started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    script_hashes={str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in
        [OWN / name for name in ['continue.py', 'confirmation.py', 'large_cold.py', 'full_validation.py', 'cli.py']]},
    stages=[])
def save():
    (OUT / 'continuation-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
def stop(reason):
    manifest.update(status='failed_or_rejected', reason=reason)
    save()
    raise SystemExit(reason)
def stage(name, script):
    cmd = [sys.executable, str(OWN / script)]
    row = dict(name=name, command=cmd, status='running', started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    manifest['stages'].append(row)
    save()
    print('start', name, flush=True)
    start = time.perf_counter()
    with (OUT / ('continuation-' + name + '.log')).open('w') as log:
        p = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    row.update(status='success' if p.returncode == 0 else 'failed', exit_code=p.returncode,
               wall_seconds=time.perf_counter() - start)
    save()
    print('finish', name, row['status'], flush=True)
    if p.returncode:
        stop(name + ' failed; inspect preserved logs')
save()
stage('confirmation', 'confirmation.py')
confirmation = json.loads((OUT / 'confirmation-summary.json').read_text())
if confirmation['failed_or_timed_out_processes'] or any(
    cell['successful_pairs'] != 7 or not cell['equivalent'] or cell['median_paired_kernel_ratio'] > 1.03
    for cell in confirmation['cells']):
    stop('original seven-cell confirmation failed a registered gate')
stage('large-cold', 'large_cold.py')
for name in ['large-cold-first-summary.json', 'large-cold-confirmation-summary.json']:
    result = json.loads((OUT / name).read_text())
    if result['failed_or_timed_out_processes'] or result['successful_pairs'] != 7 or not result['equivalent'] or result['median_paired_kernel_ratio'] > 1.03:
        stop(name + ' failed a registered gate')
stage('sanitizer', 'full_validation.py')
stage('cli', 'cli.py')
cli = json.loads((OUT / 'cli-results.json').read_text())
if len(cli) != 3 or any(cell['successful_pairs'] != 7 or not cell['science_tree_trace_identical']
    or cell['median_paired_wall_ratio'] > 1.03 for cell in cli):
    stop('completed-inference CLI audit failed equality/completion or >3% median wall regression gate')
manifest.update(status='passed_proposal_gates_pending_parent_integration',
                finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
save()
print(manifest['status'], flush=True)
