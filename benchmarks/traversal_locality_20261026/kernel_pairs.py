#!/usr/bin/env python3
"""Exact-output audits and paired fixed-work sequence measurements (development only)."""
import argparse
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py'
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = None
BASELINE_VARIANT = 'baseline'
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as f


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            h.update(block)
    return h.hexdigest()


def execute(variant, arguments, folder):
    binary = BASE / 'variants' / (BASELINE_VARIANT if variant == 'baseline' else variant) / 'sequence_driver'
    row = f.execute([str(binary), *map(str, arguments)], folder, time.perf_counter() + 180)
    if row['status'] == 'success':
        row['output'] = json.loads((folder / 'stdout.log').read_text())
    return row


def main():
    global BASELINE_VARIANT, BASE
    p = argparse.ArgumentParser()
    p.add_argument('--artifacts', type=Path, required=True)
    p.add_argument('mode', choices=['audit', 'measure'])
    p.add_argument('--variants', nargs='+', required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--calibration', type=Path)
    p.add_argument('--pairs', type=int, default=7)
    p.add_argument('--baseline-variant', default='baseline')
    o = p.parse_args()
    BASELINE_VARIANT = o.baseline_variant
    BASE = o.artifacts.resolve()
    o.directory.mkdir(parents=True, exist_ok=False)
    cells = json.loads((HERE / 'protocol.json').read_text())['intended_cells']
    protocol = dict(mode=o.mode, variants=o.variants, cells=cells, pairs=o.pairs,
                    host=f.host(), driver_sha256=f.sha(HERE / 'sequence_driver.cpp'),
                    baseline_variant=BASELINE_VARIANT,
                    binaries={v: f.sha(BASE / 'variants' / (BASELINE_VARIANT if v == 'baseline' else v) / 'sequence_driver') for v in ['baseline', *o.variants]},
                    audit_scope='All edges, 3 rounds, release/replacement, zero/short branches; 16 tips/31 sites or 64 tips/17 sites; cached and full')
    save(o.directory / 'protocol.json', protocol)
    rows, summary = [], []
    if o.mode == 'audit':
        failures = []
        for index, cell in enumerate(cells):
            for cache in ['cached', 'full']:
                expected = None
                for variant in ['baseline', *o.variants]:
                    bits = o.directory / f'{index}-{cache}-{variant}.bits'
                    arguments = ['audit', cell['model'], cell['tips'], 31 if cell['tips'] == 16 else 17,
                                 cell['shape'], cache, 3, bits]
                    row = execute(variant, arguments, o.directory / f'{index}-{cache}-{variant}')
                    row.update(cell=index, cache=cache, variant=variant)
                    if row['status'] == 'success':
                        h = digest(bits)
                        if expected is None:
                            expected = h
                        row['bit_sha256'], row['bit_bytes'], row['bit_identical'] = h, bits.stat().st_size, h == expected
                        if h != expected:
                            failures.append(dict(cell=index, cache=cache, variant=variant))
                        with bits.open('rb') as source, gzip.open(str(bits) + '.gz', 'wb', compresslevel=1) as dest:
                            while block := source.read(1024 * 1024):
                                dest.write(block)
                        bits.unlink()
                    else:
                        failures.append(dict(cell=index, cache=cache, variant=variant, status=row['status']))
                    rows.append(row)
                    save(o.directory / 'attempts.json', rows)
        save(o.directory / 'summary.json', dict(attempts=len(rows), failures=failures))
        print(json.dumps(dict(attempts=len(rows), failures=failures)), flush=True)
        return
    calibrations = json.loads(o.calibration.read_text()) if o.calibration else {}
    for index, cell in enumerate(cells):
        key = str(index)
        common = [cell['model'], cell['tips'], cell['sites'], cell['shape'], 'cached']
        if key not in calibrations:
            row = execute('baseline', ['measure', *common, 1], o.directory / f'calibrate-{index}')
            if row['status'] != 'success':
                raise RuntimeError('Calibration failed; inspect retained process')
            duration = min(row['output']['seconds'], row['output']['kernel_cpu_seconds'])
            calibrations[key] = min(1000, max(2, math.ceil(.30 / duration)))
            save(o.directory / f'calibration-attempt-{index}.json', row)
        rounds = calibrations[key]
        save(o.directory / 'calibration.json', calibrations)
        for variant in o.variants:
            ratios, cpu, rss, differences = [], [], [], []
            for rep in range(-1, o.pairs):
                pair = {}
                order = ['baseline', variant] if rep < 0 or rep % 2 == 0 else [variant, 'baseline']
                for engine in order:
                    row = execute(engine, ['measure', *common, rounds], o.directory / f'{index}-{variant}-{rep}-{engine}')
                    row.update(cell=index, variant=engine, comparison=variant, repetition=rep)
                    rows.append(row)
                    pair[engine] = row
                    save(o.directory / 'attempts.json', rows)
                a, b = pair['baseline'], pair[variant]
                if any(r['status'] != 'success' for r in pair.values()):
                    differences.append(dict(repetition=rep, statuses={v: r['status'] for v, r in pair.items()}))
                    continue
                scientific = ['checksum', 'profiles', 'patterns', 'rounds', 'tips', 'sites', 'model', 'shape', 'incremental']
                if any(a['output'][k] != b['output'][k] for k in scientific):
                    differences.append(dict(repetition=rep, reason='Scientific output differs'))
                if rep >= 0:
                    ratios.append(b['output']['seconds'] / a['output']['seconds'])
                    cpu.append(b['output']['kernel_cpu_seconds'] / a['output']['kernel_cpu_seconds'])
                    rss.append(b['process_peak_rss_bytes'] / a['process_peak_rss_bytes'])
            result = dict(cell=index, **cell, variant=variant, rounds=rounds, pairs=len(ratios),
                          ratios=ratios, median_ratio=statistics.median(ratios) if ratios else None,
                          cpu_ratios=cpu, median_cpu_ratio=statistics.median(cpu) if cpu else None,
                          rss_ratios=rss, median_rss_ratio=statistics.median(rss) if rss else None,
                          differences=differences)
            summary.append(result)
            save(o.directory / 'summary.json', summary)
            print(json.dumps(result), flush=True)
    if any(r['differences'] or r['pairs'] != o.pairs for r in summary):
        raise RuntimeError('Scientific mismatch or incomplete measured pairs; inspect preserved outputs')


if __name__ == '__main__':
    main()
