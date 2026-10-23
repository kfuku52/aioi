#!/usr/bin/env python3
"""Additional cold control, preserving the original seven cells and binaries."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import os
import re
import shlex
import statistics
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'use run_serial.py'
ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-build'
PATCHED = OUT / 'candidate-source/src/reconciliation/undated.cpp'
original = OWN / 'driver.cpp'
first_hashes = json.loads((OUT / 'first-hashes.json').read_text())
assert hashlib.sha256(original.read_bytes()).hexdigest() == first_hashes[str(original.relative_to(ROOT))]
old = 'else if(name=="large_dtlx"){c.ns=128;c.ng=128;c.calls=4;c.limits={8192,3};}'
new = 'else if(name=="large_cold"){c.ns=128;c.ng=128;c.calls=4;c.limits={0,0};}'
source = original.read_text()
assert source.count(old) == 1
generated = OUT / 'source/large-cold-driver.cpp'
generated.parent.mkdir(exist_ok=True)
generated.write_text(source.replace(old, new, 1))
flags = (BASE / 'CMakeFiles/aioi_core.dir/flags.make').read_text()
compiler = re.search(r'^# compile CXX with (.+)$', flags, re.M).group(1)
compile_flags = []
for name in ['CXX_DEFINES', 'CXX_INCLUDES', 'CXX_FLAGS']:
    compile_flags += shlex.split(re.search(r'^' + name + r' = (.*)$', flags, re.M).group(1))
link_flags = [value for value in shlex.split((BASE / 'CMakeFiles/aioi.dir/link.txt').read_text()) if value.startswith('-Wl,')]
drivers = {mode: OUT / 'build' / ('large-cold-' + mode) for mode in ['baseline', 'candidate']}
records = []
def run(name, cmd):
    row = dict(name=name, command=list(map(str, cmd)), started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    start = time.perf_counter()
    try:
        p = subprocess.run(row['command'], capture_output=True, text=True, timeout=600)
        row.update(status='success' if p.returncode == 0 else 'failed', exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)
    except subprocess.TimeoutExpired as e:
        row.update(status='timeout', exit_code=None, stdout=str(e.stdout or ''), stderr=str(e.stderr or ''))
    row['process_wall_seconds'] = time.perf_counter() - start
    records.append(row)
    (OUT / 'large-cold-commands.json').write_text(json.dumps(records, indent=2) + '\n')
    return row
def require(row):
    if row['status'] != 'success':
        raise SystemExit(row['name'] + ' ' + row['status'])
for mode, driver in drivers.items():
    cmd = [compiler, *compile_flags, str(generated)]
    if mode == 'candidate':
        cmd.append(str(PATCHED))
    cmd += [*link_flags, str(BASE / 'libaioi_core.a'), str(BASE / 'lib/libhmsbeagle.1.dylib'), '-o', str(driver)]
    require(run('build-' + mode, cmd))
allocations = {}
for mode, driver in drivers.items():
    row = run('allocation-' + mode, [driver, 'allocations', 'large_cold'])
    require(row)
    allocations[mode] = json.loads(row['stdout'])
for field in ['hash', 'calls', 'joins', 'subtree_hits', 'raw_hits']:
    assert allocations['baseline'][field] == allocations['candidate'][field], field + ' mismatch'
assert allocations['baseline']['joins'] == 4 * 631, 'control is not cold on every call'
assert allocations['baseline']['allocations'] - allocations['candidate']['allocations'] == 4 * 127 * 2
(OUT / 'large-cold-allocations.json').write_text(json.dumps(allocations, indent=2) + '\n')
hashes = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in
    [original, generated, PATCHED, Path(__file__), *drivers.values(), BASE / 'libaioi_core.a']}
(OUT / 'large-cold-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')

def panel(series, multiplier):
    rows = []
    for rep in range(-1, 7):
        for mode in (['baseline', 'candidate'] if rep % 2 == 0 else ['candidate', 'baseline']):
            row = run(series + '-' + str(rep) + '-' + mode, [drivers[mode], 'time', 'large_cold', str(multiplier)])
            row.update(rep=rep, warmup=rep == -1, mode=mode, multiplier=multiplier)
            if row['status'] == 'success':
                row.update(json.loads(row['stdout']))
            rows.append(row)
            (OUT / (series + '-raw.json')).write_text(json.dumps(rows, indent=2) + '\n')
    ratios = []
    equivalent = True
    for rep in range(7):
        pair = {row['mode']: row for row in rows if row['rep'] == rep}
        if all(row['status'] == 'success' for row in pair.values()):
            equivalent &= all(pair['baseline'][key] == pair['candidate'][key] for key in ['hash', 'calls', 'joins', 'subtree_hits', 'raw_hits'])
            ratios.append(pair['candidate']['kernel_seconds'] / pair['baseline']['kernel_seconds'])
    result = dict(cell='large_cold', multiplier=multiplier, expected_pairs=7, successful_pairs=len(ratios),
        expected_processes=16, failed_or_timed_out_processes=sum(row['status'] != 'success' for row in rows),
        equivalent=equivalent, paired_kernel_ratios=ratios,
        median_paired_kernel_ratio=statistics.median(ratios) if ratios else None)
    for mode in drivers:
        samples = [row for row in rows if row['rep'] >= 0 and row['mode'] == mode and row['status'] == 'success']
        result[mode] = {key: statistics.median(row[key] for row in samples) if samples else None for key in
            ['kernel_seconds', 'setup_seconds', 'kernel_cpu_seconds', 'setup_cpu_seconds', 'cpu_seconds', 'peak_rss_bytes', 'process_wall_seconds']}
    (OUT / (series + '-summary.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    assert len(ratios) == 7 and equivalent and result['failed_or_timed_out_processes'] == 0
    return result

initial = panel('large-cold-first', 1)
multiplier = max(1, math.ceil(1 / initial['baseline']['kernel_seconds']))
(OUT / 'large-cold-confirmation-registration.json').write_text(json.dumps(dict(
    rule='max(1,ceil(1 / initial baseline median kernel_seconds))', multiplier=multiplier,
    baseline_seconds=initial['baseline']['kernel_seconds']), indent=2) + '\n')
panel('large-cold-confirmation', multiplier)
