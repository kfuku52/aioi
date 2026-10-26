#!/usr/bin/env python3
"""Complete CLI regression controls selected from standing input metadata.

Register before timing, then use the shared run_serial.py for run and audit.
Six JC inputs cover6/9/20 genes and100/500 sites. Each receives DL/DTL/DTLX,
one excluded warmup pair and five alternating measured pairs:216 commands.
These paired controls do not estimate population-wide inference performance.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as f

HERE = Path(__file__).resolve().parent
REGISTRATION = HERE / 'cli_protocol.json'
BASE = ROOT / 'benchmarks/results/csubst-20261026/cli-pairs'
METHODS = ('aioi_DL', 'aioi_DTL', 'aioi_DTLX')
REPETITIONS = 5
EXCLUSIONS = ('git_commit', 'software_version', 'local_msc_profile_seconds',
              'runtime.seconds', 'runtime.peak_rss_bytes')


def write_new(path, value):
    with path.open('x') as output:
        output.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def selection():
    cfg = f.read(ROOT / 'benchmarks/generax/fair_suite.json')
    cfg['timing_epoch'] = 'csubst-cli-20261026-v1'
    data = f.datasets(cfg)
    sizes = sorted({d['genes'] for d in data})
    targets = (sizes[0], sizes[len(sizes) // 2], sizes[-1])
    selected = [min((d for d in data if d['genes'] == genes and d['sites'] == sites),
                    key=lambda d: d['id']) for genes in targets for sites in (100, 500)]
    return cfg, selected


def register():
    cfg, selected = selection()
    records = [dict(d, input_sha256={name: f.sha(path) for name, path in d['paths'].items()})
               for d in selected]
    write_new(REGISTRATION, dict(registered_utc=datetime.now(timezone.utc).isoformat(),
        selection='Unique standing gene-count min/median/max(6/9/20),100/500 sites; lexical firstID per size; input metadata only, before outcomes.',
        config=cfg, datasets=records, methods=METHODS, repetitions=REPETITIONS, warmup_pairs=1,
        planned_commands=216, planned_measured_pairs=90, planned_warmup_pairs=18,
        method_order='Cyclic by dataset index and repetition; each pair alternates baseline/candidate first.',
        scope='Existing standing JC inputs only; CLI regression controls, not an independent accuracy cohort or population-wide speed claim. No AA control is implied.',
        comparison='Exact full scientific run JSON, input hashes, model, backend, optimizer/search/work counters, tree bytes and parsed trace; only explicit metadata/timing exclusions.',
        exclusions=EXCLUSIONS, argument_normalization='Only argv0 becomes /ENGINE and --prefix value becomes /OUTPUT; every other option/value remains exact.',
        limits='One worker,60s whole-command ceiling,500000 native total cap,SPR5/K24,100 rounds,seed0; common ceilings do not match consumed time or work.',
        status_policy='Retain every failed/partial/timeout/late/missing/unrun slot; speed ratios only for completed scientifically exact pairs.',
        regression_review='Report every cell. Investigate paired median wall regressions above3%; this is not a whole-inference speed adoption gate by itself.',
        host_condition='Shared Apple M2 Max host; preserve unrelated long-running one-worker aioi job.',
        driver_sha256=f.sha(__file__), collector_sha256=f.sha(ROOT / 'benchmarks/generax/fair_compare.py')))
    print(json.dumps(dict(registration=str(REGISTRATION), datasets=[d['id'] for d in selected],
                         commands=216, measured_pairs=90)))


def validate_registration():
    registration = f.read(REGISTRATION)
    cfg, data = selection()
    if (registration['config'] != cfg or registration['methods'] != list(METHODS)
            or registration['repetitions'] != REPETITIONS
            or registration['driver_sha256'] != f.sha(__file__)
            or registration['collector_sha256'] != f.sha(ROOT / 'benchmarks/generax/fair_compare.py')):
        raise ValueError('Registered design or driver/collector changed; preserve old epoch')
    if [d['id'] for d in data] != [d['id'] for d in registration['datasets']]:
        raise ValueError('Metadata selection changed')
    for record in registration['datasets']:
        for name, path in record['paths'].items():
            if f.sha(path) != record['input_sha256'][name]:
                raise ValueError('Registered input changed')
    return registration, cfg, data


def scientific(path):
    value = f.read(path)
    for key in ('git_commit', 'software_version', 'local_msc_profile_seconds'):
        value.pop(key, None)
    for key in ('seconds', 'peak_rss_bytes'):
        value.get('runtime', {}).pop(key, None)
    argv = value.get('arguments', [])
    if argv:
        argv[0] = '/ENGINE'
        argv[argv.index('--prefix') + 1] = '/OUTPUT'
    return value


def differences(left, right, path=''):
    if type(left) is not type(right):
        return [path]
    if isinstance(left, dict):
        return ([path + '/' + k for k in left.keys() ^ right.keys()] +
                [p for k in left.keys() & right.keys() for p in differences(left[k], right[k], path + '/' + k)])
    if isinstance(left, list):
        if len(left) != len(right):
            return [path + '/length']
        return [p for i, (a, b) in enumerate(zip(left, right)) for p in differences(a, b, path + '/' + str(i))]
    return [] if left == right else [path]


def compare_pair(pair):
    if not all(r['status'] == 'success' and r['finished_before_deadline'] for r in pair.values()):
        return dict(exact=False, differences=['status_or_deadline'])
    before, after = [Path(pair[v]['folder']) for v in ('baseline', 'candidate')]
    changes = differences(scientific(before / 'aioi.run.json'), scientific(after / 'aioi.run.json'))
    if (before / 'aioi.gene_tree.nwk').read_bytes() != (after / 'aioi.gene_tree.nwk').read_bytes():
        changes.append('gene_tree_bytes')
    traces = [[json.loads(line) for line in (folder / 'aioi.search.jsonl').read_text().splitlines()]
              for folder in (before, after)]
    if traces[0] != traces[1]:
        changes.append('search_trace')
    return dict(exact=not changes, differences=sorted(changes))


def plan(data):
    rows = []
    for rep in range(-1, REPETITIONS):
        for index, dataset in enumerate(data):
            offset = (index + rep) % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                for variant in (('baseline', 'candidate') if rep % 2 == 0 or rep < 0 else ('candidate', 'baseline')):
                    rows.append(dict(slot=len(rows), dataset=dataset['id'], method=method,
                                     repetition=rep, variant=variant, status='not-run'))
    return rows


def run(args):
    registration, cfg, data = validate_registration()
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    engines = dict(baseline=f.engine(args.baseline), candidate=f.engine(args.aioi))
    if any(not e['available'] for e in engines.values()):
        raise ValueError('Both actual measured executables are required')
    host = f.host()
    write_new(directory / 'protocol.json', dict(registration=registration, config=cfg,
        engines=engines, host=host, registration_sha256=f.sha(REGISTRATION)))
    slots = plan(data)
    write_new(directory / 'plan.json', slots)
    f.dump(directory / 'attempts.json', slots)
    lookup = {d['id']: d for d in data}
    for index, slot in enumerate(slots):
        dataset, variant = lookup[slot['dataset']], slot['variant']
        folder = directory / 'runs' / f"{index:03d}-{slot['method']}-{variant}"
        engine = engines[variant]
        argv = f.command(dataset, slot['method'], Path(engine['path']), cfg, folder)
        measurement = f.execute(argv, folder, time.perf_counter() + cfg['budget_seconds'])
        key = f.identity(dataset, slot['method'], engine, cfg, host, slot['repetition'])
        f.seal(folder, key, measurement, dict(kind='measured', variant=variant,
               timestamp=datetime.now(timezone.utc).isoformat()))
        entry = f.cached(folder, key)
        row = f.row(dataset, slot['method'], slot['repetition'], folder, entry, cfg, False)
        row.update(slot=index, variant=variant)
        slots[index] = row
        f.dump(directory / 'attempts.json', slots)
        if index % 18 == 17:
            print(f'Completed{index + 1}/{len(slots)} CLI commands', flush=True)
    for variant, engine in engines.items():
        if f.engine(Path(engine['path'])) != engine:
            raise ValueError('Measured engine changed during timing: ' + variant)
    validate_registration()
    print('CLI timing complete; run audit after all timing series finish.', flush=True)


def audit(directory):
    registration, cfg, data = validate_registration()
    directory = directory.resolve()
    protocol = f.read(directory / 'protocol.json')
    if protocol['registration_sha256'] != f.sha(REGISTRATION):
        raise ValueError('Registration changed')
    slots = f.read(directory / 'attempts.json')
    expected = plan(data)
    if len(slots) != len(expected):
        raise ValueError('Planned denominator changed')
    lookup = {d['id']: d for d in data}
    groups = {}
    checks = Counter()
    for engine in protocol['engines'].values():
        if f.engine(Path(engine['path'])) != engine:
            raise ValueError('Measured engine changed')
    for row, planned in zip(slots, expected):
        token = (row['dataset'], row['method'], row['repetition'])
        if any(row.get(k) != planned[k] for k in ('dataset', 'method', 'repetition', 'variant', 'slot')):
            raise ValueError('Execution plan changed')
        groups.setdefault(token, {})[row['variant']] = row
        if row['status'] == 'not-run':
            continue
        dataset = lookup[row['dataset']]
        engine = protocol['engines'][row['variant']]
        key = f.identity(dataset, row['method'], engine, cfg, protocol['host'], row['repetition'])
        folder = Path(row['folder'])
        entry = f.cached(folder, key)
        replay = f.row(dataset, row['method'], row['repetition'], folder, entry, cfg, False)
        replay.update(slot=row['slot'], variant=row['variant'])
        if replay != row:
            raise ValueError('Exact execution key/inventory/row mismatch')
        if row['resource_fallback'] or row.get('cpu_seconds') is None or row['process_peak_rss_bytes'] is None:
            raise ValueError('Incomplete wall/CPU/RSS receipt')
        checks['execution_key_inventory_row_resource'] += 1
    pairs = []
    for (dataset, method, rep), pair in groups.items():
        comparison = compare_pair(pair)
        record = dict(dataset=dataset, method=method, repetition=rep, **comparison)
        if comparison['exact']:
            for field in ('wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes'):
                record[field + '_ratio'] = pair['candidate'][field] / pair['baseline'][field]
            checks['exact_warmup_pairs' if rep < 0 else 'exact_measured_pairs'] += 1
        pairs.append(record)
    summaries = []
    for dataset in data:
        for method in METHODS:
            rows = [r for r in pairs if r['dataset'] == dataset['id'] and r['method'] == method and r['repetition'] >= 0]
            accepted = [r for r in rows if r['exact']]
            summaries.append(dict(dataset=dataset['id'], genes=dataset['genes'], sites=dataset['sites'],
                model=dataset['model'], method=method, planned_pairs=REPETITIONS, exact_pairs=len(accepted),
                median_ratios={field: statistics.median(r[field + '_ratio'] for r in accepted) if accepted else None
                               for field in ('wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes')},
                statuses=dict(Counter(r['status'] for r in slots if r['dataset'] == dataset['id'] and r['method'] == method))))
    failures = [r for r in pairs if not r['exact']]
    result = dict(status='passed' if not failures else 'failed', planned_commands=len(expected),
        observed_commands=sum(r['status'] != 'not-run' for r in slots), statuses=dict(Counter(r['status'] for r in slots)),
        checks=dict(checks), measured_pair_denominator=90, warmup_pair_denominator=18,
        exclusions=EXCLUSIONS, cells=summaries, differences=failures,
        limits=registration['limits'], scope=registration['scope'], protocol_sha256=f.sha(directory / 'protocol.json'))
    write_new(directory / 'pairs.json', pairs)
    write_new(directory / 'audit.json', result)
    write_new(directory / 'summary.json', summaries)
    print(json.dumps(result), flush=True)
    if failures:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('register', 'run', 'audit'))
    parser.add_argument('--baseline', type=Path, default=ROOT / 'build-csubst-baseline-20261026/aioi')
    parser.add_argument('--aioi', type=Path, default=ROOT / 'build-csubst-20261026/aioi')
    parser.add_argument('--directory', type=Path, default=BASE)
    args = parser.parse_args()
    if args.phase == 'register':
        register()
        return
    if os.environ.get('AIOI_ROUND2_LOCK_HELD') != '1':
        parser.error('Run through benchmarks/performance_round2_20261023/run_serial.py')
    if args.phase == 'run':
        run(args)
    else:
        audit(args.directory)


if __name__ == '__main__':
    main()
