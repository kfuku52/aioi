#!/usr/bin/env python3
"""Measure complete CLI pairs; preserve failed, partial, timeout and unrun rows."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
import fair_compare as f


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def scientific_signature(folder, cell, controls):
    required = {'aioi.run.json', 'aioi.diagnostics.json', 'aioi.gene_tree.nwk',
                'aioi.search.jsonl', 'aioi.species_quality.used.tsv'}
    files = {p.name: p for p in folder.glob('aioi.*') if p.is_file()}
    if not required.issubset(files):
        raise FileNotFoundError('Missing outputs: ' + str(sorted(required - set(files))))
    result = {}
    for name, path in sorted(files.items()):
        if name in {'aioi.run.json', 'aioi.diagnostics.json'}:
            doc = json.loads(path.read_text())
            if doc['status'] != 'success' or doc['exit_code'] != 0:
                raise ValueError('Incomplete CLI document')
            if (doc['model']['substitution'] != cell['model'] or
                    doc['model']['reconciliation'] != cell['reconciliation'] or
                    doc['model']['parameter_mode'] != 'ml' or
                    doc['runtime']['threads'] != 1 or doc['runtime']['sites'] != 128 or
                    doc['runtime']['sequences'] != 8 or doc['runtime']['species'] != 8 or
                    doc['search']['root_search_mode'] != 'fixed' or
                    doc['search']['topology_moves'] != 'nni' or
                    doc['search']['seed'] != 0 or
                    doc['search']['evaluations'] > controls['total_evaluation_ceiling']):
                raise ValueError('CLI controls or budget changed')
            doc.pop('arguments', None)
            doc['runtime'].pop('seconds', None)
            doc['runtime'].pop('peak_rss_bytes', None)
            result[name] = digest(doc)
        else:
            result[name] = sha(path)
    return result


def command(binary, cell, controls, folder):
    paths = {key: str((ROOT / value).resolve()) for key, value in cell['paths'].items()}
    return [str(binary), 'infer', '--species-tree', paths['species'], '--gene-tree', paths['initial'],
            '--alignment', paths['alignment'], '--mapping', paths['mapping'], '--datatype', cell['datatype'],
            '--model', cell['model'], '--parameter-mode', controls['parameter_mode'],
            '--reconciliation', cell['reconciliation'], '--root-search', controls['root_search'],
            '--root-support', controls['root_support'], '--topology-moves', controls['topology_moves'],
            '--candidate-refinements', str(controls['candidate_refinements']),
            '--max-evaluations', str(controls['max_evaluations']), '--max-rounds', str(controls['max_rounds']),
            '--branch-optimization', controls['branch_optimization'], '--threads', str(controls['threads']),
            '--seed', str(controls['seed']), '--prefix', str(folder / 'aioi')]


def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py'
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--epoch', choices=['pilot', 'confirmation'], default='pilot')
    p.add_argument('--pilot-directory', type=Path)
    o = p.parse_args()
    suite_path = HERE / 'suite.json'
    suite = json.loads(suite_path.read_text())
    binaries = {'baseline': o.baseline.resolve(), 'candidate': o.candidate.resolve()}
    engines = {variant: f.engine(path) for variant, path in binaries.items()}
    if not all(row['available'] for row in engines.values()):
        raise FileNotFoundError('Both actual executables are required')
    frozen_scripts = {str(path): sha(path) for path in [Path(__file__), ROOT / 'benchmarks/generax/fair_compare.py', suite_path]}

    def verify_inputs():
        for cell in suite['cells']:
            for key, relative in cell['paths'].items():
                if sha(ROOT / relative) != cell['input_sha256'][key]:
                    raise ValueError('Input changed: ' + relative)

    verify_inputs()
    pilot = None
    repeats = {cell['id']: 7 for cell in suite['cells']}
    if o.epoch == 'confirmation':
        if o.pilot_directory is None:
            raise ValueError('Confirmation requires --pilot-directory')
        pilot_protocol = json.loads((o.pilot_directory / 'protocol.json').read_text())
        if pilot_protocol['suite_sha256'] != sha(suite_path) or pilot_protocol['engines'] != engines:
            raise ValueError('Confirmation must retain exact suite, executables and libraries')
        pilot = json.loads((o.pilot_directory / 'summary.json').read_text())
        pilot_rows = json.loads((o.pilot_directory / 'attempts.json').read_text())
        for cell in suite['cells']:
            walls = [r['measurement']['wall_seconds'] for r in pilot_rows
                     if r['cell'] == cell['id'] and r['variant'] == 'baseline' and not r['warmup']
                     and r['status'] == 'success']
            if walls and statistics.median(walls) < .25:
                repeats[cell['id']] = 21
    target = o.directory.resolve()
    target.mkdir(parents=True, exist_ok=False)
    protocol = dict(created_utc=datetime.now(timezone.utc).isoformat(), suite=suite,
                    suite_sha256=sha(suite_path), scripts=frozen_scripts, engines=engines, host=f.host(),
                    epoch=o.epoch, measured_pairs=repeats,
                    pilot_directory=str(o.pilot_directory.resolve()) if o.pilot_directory else None,
                    exclusions=['arguments', 'runtime.seconds', 'runtime.peak_rss_bytes'],
                    failure_policy='Stop remaining repetitions of a cell after incomplete or unequal pair; retain all remaining planned rows as not-run; continue other cells')
    dump(target / 'protocol.json', protocol)
    rows = []
    for cell_index, cell in enumerate(suite['cells']):
        for repeat in range(repeats[cell['id']] + 1):
            order = ['baseline', 'candidate'] if (repeat + cell_index) % 2 == 0 else ['candidate', 'baseline']
            for variant in order:
                row = dict(cell=cell['id'], repeat=repeat, warmup=repeat == 0, variant=variant,
                           status='not-run', reason='pending', folder=str(target / 'runs' / f'{cell_index:02d}-{cell["id"]}-{repeat:02d}-{variant}'))
                rows.append(row)
    pairs = []

    def save():
        dump(target / 'attempts.json', rows)
        dump(target / 'pairs.json', pairs)

    save()
    for cell in suite['cells']:
        reference = None
        for repeat in range(repeats[cell['id']] + 1):
            records = [r for r in rows if r['cell'] == cell['id'] and r['repeat'] == repeat]
            for row in records:
                folder = Path(row['folder'])
                args = command(binaries[row['variant']], cell, suite['controls'], folder)
                row.update(status='running', command=args)
                save()
                try:
                    measured = f.execute(args, folder, time.perf_counter() + suite['controls']['timeout_seconds'])
                    row.update(measurement=measured, status=measured['status'], inventory=f.inventory(folder))
                    if row['status'] == 'success':
                        if not measured['finished_before_deadline']:
                            row['status'] = 'late-output'
                        else:
                            row['scientific_signature'] = scientific_signature(folder, cell, suite['controls'])
                except FileNotFoundError as error:
                    row.update(status='missing', error=str(error))
                except Exception as error:
                    row.update(status='failed', error=repr(error))
                row.pop('reason', None)
                save()
            by_variant = {r['variant']: r for r in records}
            equal = all(r['status'] == 'success' for r in records)
            if equal:
                baseline = by_variant['baseline']['scientific_signature']
                equal = baseline == by_variant['candidate']['scientific_signature']
                if reference is None:
                    reference = baseline
                equal = equal and baseline == reference
            pair = dict(cell=cell['id'], repeat=repeat, warmup=repeat == 0, scientific_equal=equal,
                        statuses={r['variant']: r['status'] for r in records})
            if equal:
                b, c = (by_variant[name]['measurement'] for name in ['baseline', 'candidate'])
                for source, key in [('wall_seconds', 'wall_ratio'), ('cpu_seconds', 'cpu_ratio'),
                                    ('process_peak_rss_bytes', 'rss_ratio')]:
                    pair[key] = c[source] / b[source] if b.get(source) and c.get(source) is not None else None
            pairs.append(pair)
            save()
            print(json.dumps(pair, allow_nan=False), flush=True)
            if not equal:
                for remaining in rows:
                    if remaining['cell'] == cell['id'] and remaining['status'] == 'not-run':
                        remaining['reason'] = 'earlier incomplete or scientifically unequal pair'
                save()
                break
    changed = []
    for variant, binary in binaries.items():
        if f.engine(binary) != engines[variant]:
            changed.append('engine:' + variant)
    for name, expected in frozen_scripts.items():
        if sha(Path(name)) != expected:
            changed.append(name)
    verify_inputs()
    cells = {}
    for cell in suite['cells']:
        measured = [row for row in pairs if row['cell'] == cell['id'] and not row['warmup']]
        complete = len(measured) == repeats[cell['id']] and all(r['scientific_equal'] for r in measured)
        entry = dict(planned_pairs=repeats[cell['id']], completed_equal_pairs=sum(r['scientific_equal'] for r in measured), complete=complete)
        if complete:
            for key in ['wall_ratio', 'cpu_ratio', 'rss_ratio']:
                entry[key] = statistics.median(row[key] for row in measured) if all(row.get(key) is not None for row in measured) else None
        cells[cell['id']] = entry
    all_complete = all(row['status'] == 'success' for row in rows) and all(row['scientific_equal'] for row in pairs)
    aggregate = math.exp(statistics.mean(math.log(row['wall_ratio']) for row in cells.values())) if all_complete else None
    gate = bool(all_complete and not changed and aggregate <= .97 and
                all(row['wall_ratio'] <= 1.05 and row.get('rss_ratio') is not None and row['rss_ratio'] <= 1.10 for row in cells.values()))
    result = dict(status='passed' if gate else 'failed', epoch=o.epoch, cells=cells,
                  planned_processes=len(rows), status_counts=dict(Counter(row['status'] for row in rows)),
                  all_complete=all_complete, aggregate_wall_ratio=aggregate, provenance_changes=changed,
                  independent_confirmation=bool(gate and o.epoch == 'confirmation' and pilot and pilot['status'] == 'passed'),
                  scope='Six related small fixed-workload complete inference cells; no large-family or accuracy speed claim')
    dump(target / 'summary.json', result)
    print(json.dumps(result, indent=2, allow_nan=False))
    if not gate:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
