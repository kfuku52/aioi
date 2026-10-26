#!/usr/bin/env python3
"""Preregistered AA8/256 complete-inference controls and all five methods.

register deterministically copies the smallest existing6–8-gene LG+G4+I input
and its first256sites. run measures DL/DTL/DTLX before/after plus GeneRax DL/DTL,
with one warmup and five repeats. audit is separate, after all timing finishes.
Use shared run_serial.py for run/audit; Python remains development-only.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as f
spec = importlib.util.spec_from_file_location('csubst_cli_control', HERE / 'cli_pairs.py')
cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
BASE = ROOT / 'benchmarks/results/csubst-20261026-followup/aa-control'
INPUT = ROOT / 'benchmarks/results/csubst-20261026-followup/aa-input'
SUITE, PROTOCOL = HERE / 'aa_suite.json', HERE / 'aa_protocol.json'
NATIVE = ('aioi_DL', 'aioi_DTL', 'aioi_DTLX')
REPEATS = 5
HELPERS = ('benchmarks/csubst_20261026/cli_pairs.py', 'benchmarks/generax/fair_compare.py',
           'benchmarks/generax/fig5_pilot_verify.py', 'benchmarks/generax/fig5_pilot_study.py',
           'benchmarks/generax/trees.py', 'schemas/run.schema.json')


def write_new(path, value):
    with path.open('x') as output: output.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def source_selection():
    cfg = f.read(ROOT / 'benchmarks/generax/fair_performance_adoption_20261022_fresh_before_suite.json')
    candidates = [d for d in f.datasets(cfg) if 6 <= d['genes'] <= 8 and d['sites'] >= 256
                  and d.get('datatype') == 'aa' and d['model'] == 'LG+G4+I']
    return min(candidates, key=lambda d: (d['genes'], d['sites'], d['id']))


def fasta(path):
    sequences = {}; label = None
    for line in Path(path).read_text().splitlines():
        if line.startswith('>'):
            label = line[1:].strip()
            if label in sequences: raise ValueError('Duplicate AA label')
            sequences[label] = ''
        elif line.strip(): sequences[label] += ''.join(line.split()).upper()
    return sequences


def register():
    selected = source_selection()
    if selected['genes'] != 8 or selected['sites'] != 1024: raise ValueError('Metadata scope changed')
    if any(p.exists() for p in (SUITE, PROTOCOL, INPUT)): raise ValueError('Preserve existing AA registration/input epoch')
    source_hashes = {k: f.sha(p) for k, p in selected['paths'].items()}
    case = INPUT / 'AA8-first256'; case.mkdir(parents=True, exist_ok=False)
    for field, name in (('species', 'species.nwk'), ('mapping', 'mapping.tsv'), ('initial', 'initial.nwk'), ('truth', 'truth.nwk')):
        shutil.copy2(selected['paths'][field], case / name)
    sequences = fasta(selected['paths']['alignment'])
    if len(sequences) != 8 or any(len(s) != 1024 for s in sequences.values()): raise ValueError('Source AA dimensions differ')
    (case / 'alignment.fasta').write_text(''.join('>' + label + '\n' + text[:256] + '\n' for label, text in sequences.items()))
    dataset = dict(id='AA8-first256', family='AA-8', suite='synthetic-AA-prefix-regression', datatype='aa',
        model='LG+G4+I', sites=256, genes=8, eta_true=selected['eta_true'], directory=str(case),
        initial=str(case / 'initial.nwk'), truth=str(case / 'truth.nwk'), alignment=str(case / 'alignment.fasta'))
    write_new(INPUT / 'datasets.json', [dataset])
    write_new(INPUT / 'input-sha256.json', {str(p.relative_to(INPUT)): f.sha(p) for p in case.iterdir()})
    cfg = f.read(ROOT / 'benchmarks/generax/fair_suite.json')
    cfg.update(description='CSUBST AA8/256 affected-scope regression: first256sites of metadata-selected existingAA-8; all five methods; no new independent accuracy family.',
        sources=[dict(directory=str(INPUT.relative_to(ROOT)), select='all', namespace='csubst-aa-control')],
        substitution_models=['LG+G4+I'], repetitions=REPEATS, timing_epoch='csubst-aa8-256-control-20261026-v1')
    write_new(SUITE, cfg); data = f.datasets(cfg)
    write_new(PROTOCOL, dict(registered_utc=datetime.now(timezone.utc).isoformat(),
        selection='Existing fresh-AA manifest;6–8genes,>=256sites,LG+G4+I; minimumgenes/sites/ID; deterministic first256columns. Dimension decided before followup/AA outcomes.',
        source_dataset=selected, source_input_sha256=source_hashes,
        datasets=[dict(d, input_sha256={k: f.sha(p) for k, p in d['paths'].items()}) for d in data],
        suite_sha256=f.sha(SUITE), methods=list(f.METHODS), repetitions=5, warmups=1,
        planned_commands=48, native_measured_pairs=15, native_warmup_pairs=3,
        external_measured_commands=10, external_warmup_commands=2,
        comparison='Exact full native scientific model/tree/trace/work via original cli_pairs explicit exclusions. Every input also receives both GeneRax methods.',
        preflight='If a warmup method is incomplete, retain its rows and mark its remaining planned commands not-run-preflight-incomplete; never infer success.',
        ceilings='Each command60s;native total500000,100rounds,SPR5/K24,seed0,oneworker. Equal ceilings differ from matched consumed time/CPU/evaluations.',
        review='All native measured/warmup pairs must complete exactly. Investigate median wall ratio>1.03; whole-inference improvement requires>=5% median wall reduction and repeat-bootstrap upper<1.',
        scope='Derived first256sites of one previously used syntheticAA8family,original1024source untouched/hash-retained; repeats do not create biological replication. JC216 separate. Never rank raw joint likelihood across tools.',
        audit='Independent Pade AA pruning/Gamma-I,schemas,allkeys/inventories/resources,finaldense,independentRF; all failures/timeouts/missing retained.',
        driver_sha256=f.sha(__file__), helpers={p: f.sha(ROOT / p) for p in HELPERS}))
    print(json.dumps(dict(suite=str(SUITE), protocol=str(PROTOCOL), dataset=data[0]['id'], commands=48)))


def validate():
    cfg, registration = f.read(SUITE), f.read(PROTOCOL)
    if registration['suite_sha256'] != f.sha(SUITE) or registration['driver_sha256'] != f.sha(__file__): raise ValueError('AA frozen design/driver changed')
    for path, digest in registration['helpers'].items():
        if f.sha(ROOT / path) != digest: raise ValueError('AA helper changed: ' + path)
    for d in registration['datasets']:
        for name, path in d['paths'].items():
            if f.sha(path) != d['input_sha256'][name]: raise ValueError('Derived AA input changed')
    source = registration['source_dataset']
    for name, path in source['paths'].items():
        if f.sha(path) != registration['source_input_sha256'][name]: raise ValueError('Original AA input changed')
    original, derived = fasta(source['paths']['alignment']), fasta(registration['datasets'][0]['paths']['alignment'])
    if derived != {k: v[:256] for k, v in original.items()}: raise ValueError('AA prefix derivation differs')
    return cfg, f.datasets(cfg), registration


def plan(data):
    rows = []
    for rep in range(-1, REPEATS):
        for index, d in enumerate(data):
            offset = (index + rep) % 5
            for method in f.METHODS[offset:] + f.METHODS[:offset]:
                order = (('baseline', 'candidate') if rep % 2 == 0 or rep < 0 else ('candidate', 'baseline')) if method in NATIVE else ('GeneRax',)
                for variant in order:
                    rows.append(dict(slot=len(rows), dataset=d['id'], family=d['family'], suite=d['suite'], sites=d['sites'],
                        genes=d['genes'], species=d['species'], method=method, repetition=rep, variant=variant,
                        status='not-run', metrics=None, reused=False))
    return rows


def run(args):
    cfg, data, registration = validate(); directory = args.directory.resolve(); directory.mkdir(parents=True, exist_ok=False)
    engines = dict(baseline=f.engine(args.baseline), candidate=f.engine(args.aioi), GeneRax=f.engine(args.generax))
    if any(not e['available'] for e in engines.values()): raise ValueError('Actual native/GeneRax engines required')
    host = f.host(); write_new(directory / 'protocol.json', dict(config=cfg, registration=registration,
        engines=engines, host=host, registration_sha256=f.sha(PROTOCOL)))
    slots = plan(data); write_new(directory / 'plan.json', slots); f.dump(directory / 'attempts.json', slots)
    lookup = {d['id']: d for d in data}; incomplete = set()
    for index, slot in enumerate(slots):
        if slot['repetition'] >= 0 and slot['method'] in incomplete:
            slots[index]['status'] = 'not-run-preflight-incomplete'; f.dump(directory / 'attempts.json', slots); continue
        d, variant = lookup[slot['dataset']], slot['variant']; engine = engines[variant]
        folder = directory / 'runs' / f"{index:03d}-{slot['method']}-{variant}"
        argv = f.command(d, slot['method'], Path(engine['path']), cfg, folder)
        if variant == 'GeneRax':
            inputs = directory / 'inputs' / f'{index:03d}'; inputs.mkdir(parents=True)
            (inputs / 'mapping.link').write_text(d['mapping_link']); (inputs / 'families.txt').write_text(f.families_text(d, inputs / 'mapping.link'))
            argv[argv.index('--families') + 1] = str(inputs / 'families.txt')
        measured = f.execute(argv, folder, time.perf_counter() + cfg['budget_seconds'])
        if variant == 'GeneRax':
            if measured['status'] == 'partial': measured['status'] = 'failed'
            shutil.copytree(inputs, folder / 'input-config')
        key = f.identity(d, slot['method'], engine, cfg, host, slot['repetition'])
        f.seal(folder, key, measured, dict(kind='measured', variant=variant, timestamp=datetime.now(timezone.utc).isoformat()))
        row = f.row(d, slot['method'], slot['repetition'], folder, f.cached(folder, key), cfg, False)
        row.update(slot=index, variant=variant); slots[index] = row; f.dump(directory / 'attempts.json', slots)
        if slot['repetition'] < 0 and row['status'] != 'success': incomplete.add(slot['method'])
        print(json.dumps(dict(slot=index, method=slot['method'], variant=variant, repetition=slot['repetition'], status=row['status'])), flush=True)
    for engine in engines.values():
        if f.engine(Path(engine['path'])) != engine: raise ValueError('AA measured engine changed')
    validate(); print('AA timing complete; audit after all other timing finishes.', flush=True)


def interval(values):
    rng = random.Random(20261026)
    draws = sorted(statistics.median(rng.choices(values, k=len(values))) for _ in range(5000))
    return [draws[125], draws[4874]]


def audit(directory):
    from fig5_pilot_verify import likelihood, gamma_error, independent_rf
    import jsonschema
    cfg, data, registration = validate(); directory = directory.resolve()
    protocol = f.read(directory / 'protocol.json'); slots = f.read(directory / 'attempts.json'); expected = plan(data)
    if len(slots) != len(expected) or protocol['registration_sha256'] != f.sha(PROTOCOL): raise ValueError('AA denominator/registration differs')
    lookup = {d['id']: d for d in data}; schema = f.read(ROOT / 'schemas/run.schema.json')
    checks, groups, independent = Counter(), {}, {}; maximum = dict(AA=0., gamma=0.)
    for engine in protocol['engines'].values():
        if f.engine(Path(engine['path'])) != engine: raise ValueError('AA measured engine changed')
    for row, planned in zip(slots, expected):
        if any(row[k] != planned[k] for k in ('slot', 'dataset', 'method', 'variant', 'repetition')): raise ValueError('AA plan changed')
        if row['method'] in NATIVE: groups.setdefault((row['dataset'], row['method'], row['repetition']), {})[row['variant']] = row
        if row['status'].startswith('not-run'): continue
        d = lookup[row['dataset']]; engine = protocol['engines'][row['variant']]
        key = f.identity(d, row['method'], engine, cfg, protocol['host'], row['repetition']); folder = Path(row['folder'])
        replay = f.row(d, row['method'], row['repetition'], folder, f.cached(folder, key), cfg, False); replay.update(slot=row['slot'], variant=row['variant'])
        if replay != row or row['resource_fallback'] or row.get('cpu_seconds') is None or row['process_peak_rss_bytes'] is None: raise ValueError('AA key/inventory/row/resources differ')
        checks['execution_key_inventory_row_resource'] += 1
        if row['status'] not in ('success', 'partial'): continue
        for rooted, field in ((False, 'unrooted_rf'), (True, 'rooted_rf')):
            if independent_rf(d['paths']['truth'], row['tree_path'], rooted) != row['metrics'][field]: raise ValueError('AA independentRF differs')
            checks['independent_RF'] += 1
        if row['method'] not in NATIVE: checks['GeneRax_contract'] += 1; continue
        record = f.read(folder / 'aioi.run.json'); jsonschema.validate(record, schema)
        if abs(record['final_reconciliation_log_difference']) > 1e-7: raise ValueError('AA final dense differs')
        token = f.digest(dict(model=record['model'], tree_sha256=row['tree_sha256'], alignment=f.sha(d['paths']['alignment'])))
        if token not in independent: independent[token] = likelihood(row['tree_path'], fasta(d['paths']['alignment']), record['model'])
        error = abs(independent[token] - record['scores']['log_sequence']); gamma = gamma_error(record['model'])
        if error > 1e-7 or gamma > 1e-8: raise ValueError('Independent AA/Gamma differs')
        maximum['AA'] = max(maximum['AA'], error); maximum['gamma'] = max(maximum['gamma'], gamma); checks['native_schema_AA_gamma_final_dense'] += 1
    pairs = []
    for (dataset, method, rep), pair in groups.items():
        comparison = cli.compare_pair(pair); record = dict(dataset=dataset, method=method, repetition=rep, **comparison)
        if comparison['exact']:
            for field in ('wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes'): record[field + '_ratio'] = pair['candidate'][field] / pair['baseline'][field]
            checks['exact_warmup_pairs' if rep < 0 else 'exact_measured_pairs'] += 1
        pairs.append(record)
    summaries = []
    for method in NATIVE:
        rows = [r for r in pairs if r['method'] == method and r['repetition'] >= 0 and r['exact']]
        summaries.append(dict(method=method, planned_pairs=5, exact_pairs=len(rows),
            medians={k: statistics.median(r[k + '_ratio'] for r in rows) if rows else None for k in ('wall_seconds', 'cpu_seconds', 'process_peak_rss_bytes')},
            wall_median_ci95=interval([r['wall_seconds_ratio'] for r in rows]) if rows else None))
    five = [r for r in slots if r['variant'] != 'baseline' and r['repetition'] >= 0]
    write_new(directory / 'five-method-summary.json', f.aggregate(five, data))
    failures = [r for r in pairs if not r['exact']]
    result = dict(status='passed' if not failures and all(r['status'] == 'success' for r in slots) else 'failed',
        planned_commands=48, observed_commands=sum(not r['status'].startswith('not-run') for r in slots),
        statuses=dict(Counter(r['status'] for r in slots)), checks=dict(checks), native_measured_pair_denominator=15,
        native_warmup_pair_denominator=3, independent_pruning_unique_states=len(independent), maximum_errors=maximum,
        pairs=pairs, native_cells=summaries, scope=registration['scope'], protocol_sha256=f.sha(directory / 'protocol.json'))
    write_new(directory / 'audit.json', result); print(json.dumps(result), flush=True)
    if result['status'] != 'passed': raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('register', 'run', 'audit'))
    parser.add_argument('--baseline', type=Path, default=ROOT / 'build-csubst-baseline-20261026/aioi')
    parser.add_argument('--aioi', type=Path, default=ROOT / 'build-csubst-20261026/aioi')
    parser.add_argument('--generax', type=Path, default=ROOT / '.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax')
    parser.add_argument('--directory', type=Path, default=BASE); args = parser.parse_args()
    if args.phase == 'register': register(); return
    if os.environ.get('AIOI_ROUND2_LOCK_HELD') != '1': parser.error('Use shared run_serial.py')
    if args.phase == 'run': run(args)
    else: audit(args.directory)


if __name__ == '__main__': main()
