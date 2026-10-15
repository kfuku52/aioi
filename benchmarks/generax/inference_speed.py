"""Serial paired complete inference from a frozen five-method cohort.

Metadata selects one 500-site input per independent family, all three native
models. Original budgets/commands remain intact; primary runs have profiling off.
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import time

from fair_compare import cached, dump, engine, execute, host, read, sha


SCIENCE = ['scores', 'model', 'search', 'solver', 'parameter_diagnostics', 'outputs',
           'reconciliation_state', 'reconciliation_state_sha256', 'dtlx_initialization',
           'root_support', 'seed_diagnostics', 'substitution_Q', 'msc_eta', 'model_id',
           'status', 'exit_code', 'warnings']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--before', type=Path, required=True)
    p.add_argument('--after', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--repetitions', type=int, default=5)
    a = p.parse_args()
    if a.directory.exists() or not 1 <= a.repetitions <= 20:
        p.error('Use a fresh output directory and 1..20 repetitions')
    source = read(a.source / 'protocol.json')
    prior = read(a.source / 'results.json')
    candidates = collections.defaultdict(list)
    for d in source['datasets']:
        if d['sites'] == 500:
            candidates[d['family']].append(d)
    selected = [sorted(rows, key=lambda d: d['id'])[0]
                for _, rows in sorted(candidates.items())]
    assert len(selected) == 20 and len(source['datasets']) == 112
    engines = {name: engine(path) for name, path in [('before', a.before), ('after', a.after)]}
    a.directory.mkdir(parents=True)
    protocol = dict(schema='aioi-paired-inference-speed-1', selection='metadata-first 500-site input per family; no accuracy selection',
                    source_protocol_sha256=sha(a.source / 'protocol.json'), datasets=selected,
                    models=['aioi_DL', 'aioi_DTL', 'aioi_DTLX'], repetitions=a.repetitions,
                    ordering='serial pairs, alternate engine order by case/repetition',
                    budget_seconds=source['config']['budget_seconds'], engines=engines,
                    host=host(), helper_sha256=sha(Path(__file__)),
                    limits='One warmup per engine/input/model before timed pairs; whole-process wall/CPU/exact wait4 peak RSS; all trial limits unchanged; no idle-host assumption')
    dump(a.directory / 'protocol.json', protocol)
    rows = []
    exact = 0
    for case, d in enumerate(selected):
        for model_index, model in enumerate(protocol['models']):
            original = next(r for r in prior if r['dataset'] == d['id'] and r['method'] == model and r['repetition'] == 0)
            entry = read(Path(original['folder']) / 'cache-entry.json')
            cached(Path(original['folder']), entry['identity'])
            original_args = read(Path(original['folder']) / 'command.json')
            assert '--profile-timing' not in original_args
            assert original['status'] == 'success'
            baseline = None
            for repetition in range(-1, a.repetitions):
                order = ['before', 'after'] if (case + model_index + repetition) % 2 == 0 else ['after', 'before']
                pair = {}
                for name in order:
                    folder = a.directory / 'runs' / f'{case:02d}-{model}-{repetition}-{name}'
                    args = list(original_args)
                    args[0] = engines[name]['path']
                    args[args.index('--prefix') + 1] = str(folder / 'aioi')
                    result = execute(args, folder, time.perf_counter() + protocol['budget_seconds'])
                    row = dict(dataset=d['id'], family=d['family'], suite=d['suite'], model=model,
                               repetition=repetition, warmup=repetition == -1, engine=name, measurement=result)
                    if result['exit_code'] in (0, 6):
                        run = read(folder / 'aioi.run.json')
                        row['scientific_sha256'] = hashlib.sha256(json.dumps({key: run[key] for key in SCIENCE}, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
                        row['tree_sha256'] = sha(folder / 'aioi.gene_tree.nwk')
                        row['trace_sha256'] = sha(folder / 'aioi.search.jsonl')
                    rows.append(row)
                    pair[name] = row
                    dump(a.directory / 'results.json', rows)
                valid = all(x['measurement']['exit_code'] in (0, 6) for x in pair.values())
                if valid:
                    for key in ['scientific_sha256', 'tree_sha256', 'trace_sha256']:
                        assert pair['before'][key] == pair['after'][key], (d['id'], model, repetition, key)
                    if baseline is None:
                        baseline = pair['before']['scientific_sha256']
                    assert pair['before']['scientific_sha256'] == baseline
                    if repetition >= 0:
                        exact += 1
                print(json.dumps(dict(dataset=d['id'], model=model, repetition=repetition,
                                      statuses={n: r['measurement']['status'] for n, r in pair.items()}, exact=valid)), flush=True)
    assert {name: engine(Path(v['path'])) for name, v in engines.items()} == engines
    measured = [r for r in rows if not r['warmup']]
    groups = collections.defaultdict(dict)
    for row in measured:
        groups[row['dataset'], row['model'], row['repetition']][row['engine']] = row
    family_logs = collections.defaultdict(list)
    ratios, cpu_ratios = [], []
    for (dataset, model, repetition), pair in groups.items():
        if not all(r['measurement']['status'] == 'success' for r in pair.values()):
            continue
        before, after = [pair[n]['measurement'] for n in ['before', 'after']]
        ratio = after['wall_seconds'] / before['wall_seconds']
        ratios.append(ratio)
        cpu_ratios.append(after['cpu_seconds'] / before['cpu_seconds'])
        family_logs[pair['before']['family']].append(math.log(ratio))
    means = [statistics.mean(values) for values in family_logs.values()]
    rng = random.Random(2026101503)
    bootstrap = sorted(math.exp(statistics.mean(rng.choices(means, k=len(means)))) for _ in range(5000)) if means else []
    summary = dict(status='complete', measured_processes=len(measured), warmups=len(rows)-len(measured),
                   statuses=dict(collections.Counter(r['measurement']['status'] for r in measured)),
                   exact_scientific_tree_trace_pairs=exact, eligible_timing_pairs=len(ratios), families=len(means),
                   median_paired_wall_ratio=statistics.median(ratios) if ratios else None,
                   median_paired_cpu_ratio=statistics.median(cpu_ratios) if cpu_ratios else None,
                   family_geometric_wall_ratio=math.exp(statistics.mean(means)) if means else None,
                   exploratory_family_bootstrap_95_interval=[bootstrap[124], bootstrap[4874]] if bootstrap else None)
    dump(a.directory / 'summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
