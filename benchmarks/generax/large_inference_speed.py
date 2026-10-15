"""Serial paired large native inference; explicit fixed-work/partial denominators.

Design and generated input inventory must be frozen before implementation.
Profiling is a separate diagnostic experiment, never a primary timing sample.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import statistics
import time

from fair_compare import dump, engine, execute, host, read, sha
from inference_speed import SCIENCE


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-profiles', type=Path, required=True)
    p.add_argument('--before', type=Path, required=True)
    p.add_argument('--after', type=Path, required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--repetitions', type=int, default=3)
    p.add_argument('--models', nargs='+',choices=['DL','DTL','DTLX'],default=['DL','DTL','DTLX'])
    a = p.parse_args()
    if a.directory.exists() or not 1 <= a.repetitions <= 20:
        p.error('Preserve evidence: fresh directory and 1..20 repetitions required')
    source = read(a.baseline_profiles)
    engines = {n: engine(f) for n, f in [('before', a.before), ('after', a.after)]}
    a.directory.mkdir(parents=True)
    protocol = dict(schema='aioi-large-paired-inference-speed-1',
                    source_sha256=sha(a.baseline_profiles), datasets=source,
                    models=a.models, repetitions=a.repetitions,
                    engines=engines, host=host(), helper_sha256=sha(Path(__file__)),
                    ordering='serial, alternate by case/model/repetition; one warmup per engine/case/model',
                    wall_seconds=60, scope='Frozen source commands; profiling disabled; binary/model/zero DL transfer varied. Partial is not convergence')
    dump(a.directory / 'protocol.json', protocol)
    rows = []
    for case, item in enumerate(source):
        folder = Path(item['measurement']['folder'])
        original = read(folder / 'command.json')
        data = Path(original[original.index('--species-tree') + 1]).parent
        assert {f.name: sha(f) for f in data.iterdir()} == item['inventory']
        for model_index, model in enumerate(protocol['models']):
            rates = a.directory / f'rates-{model}.json'
            if not rates.exists():
                dump(rates, dict(duplication=.02, transfer=0 if model == 'DL' else .01, loss=.3))
            stable = None
            for repetition in range(-1, a.repetitions):
                order = ['before', 'after'] if (case + model_index + repetition) % 2 == 0 else ['after', 'before']
                pair = {}
                for name in order:
                    target = a.directory / 'runs' / f'{case:02}-{model}-{repetition}-{name}'
                    args = list(original)
                    i = args.index('--profile-timing'); del args[i:i + 2]
                    args[0] = engines[name]['path']
                    args[args.index('--prefix') + 1] = str(target / 'aioi')
                    args[args.index('--reconciliation') + 1] = model
                    args[args.index('--dtl-parameters') + 1] = str(rates)
                    if model != 'DTLX':
                        i = args.index('--x-rate'); del args[i:i + 2]
                    result = execute(args, target, time.perf_counter() + protocol['wall_seconds'])
                    row = dict(case=item['case'], model=model, engine=name, repetition=repetition,
                               warmup=repetition == -1, measurement=result)
                    if result['exit_code'] in (0, 6):
                        run = read(target / 'aioi.run.json')
                        row['scientific_sha256'] = hashlib.sha256(json.dumps({k: run[k] for k in SCIENCE}, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
                        row['tree_sha256'] = sha(target / 'aioi.gene_tree.nwk')
                        row['trace_sha256'] = sha(target / 'aioi.search.jsonl')
                        row['search'] = run['search']
                    rows.append(row); pair[name] = row
                    dump(a.directory / 'results.json', rows)
                if all(r['measurement']['exit_code'] in (0, 6) for r in pair.values()):
                    keys = ['scientific_sha256', 'tree_sha256', 'trace_sha256']
                    assert all(pair['before'][k] == pair['after'][k] for k in keys), (case, model, repetition)
                    if stable is None: stable = pair['before']['scientific_sha256']
                    assert stable == pair['before']['scientific_sha256']
                print(json.dumps(dict(case=item['case'], model=model, repetition=repetition,
                                      statuses={n: r['measurement']['status'] for n, r in pair.items()})), flush=True)
    assert {n: engine(Path(v['path'])) for n, v in engines.items()} == engines
    groups = collections.defaultdict(dict)
    for r in rows:
        if not r['warmup']:
            c = r['case']; groups[c['species'], c['genes'], c['shape'], r['model'], r['repetition']][r['engine']] = r
    summaries = collections.defaultdict(list)
    for key, pair in groups.items():
        if all(r['measurement']['exit_code'] in (0, 6) for r in pair.values()):
            assert pair['before']['scientific_sha256'] == pair['after']['scientific_sha256']
            summaries[key[:-1]].append(pair)
    summary = dict(measured_processes=sum(not r['warmup'] for r in rows), warmups=sum(r['warmup'] for r in rows),
                   statuses=dict(collections.Counter(r['measurement']['status'] for r in rows if not r['warmup'])),
                   exact_returned_pairs=sum(len(v) for v in summaries.values()), cells=[])
    cell_keys=sorted({key[:-1] for key in groups})
    for key in cell_keys:
        pairs=summaries[key]
        statuses=dict(collections.Counter(r['measurement']['status'] for k,v in groups.items() if k[:-1]==key for r in v.values()))
        if not pairs:
            summary['cells'].append(dict(species=key[0],genes=key[1],shape=key[2],model=key[3],pairs=0,statuses=statuses))
            continue
        def metric(n, k): return statistics.median(r[n]['measurement'][k] for r in pairs)
        summary['cells'].append(dict(species=key[0], genes=key[1], shape=key[2], model=key[3], pairs=len(pairs),statuses=statuses,
            before_wall=metric('before','wall_seconds'), after_wall=metric('after','wall_seconds'),
            median_wall_ratio=statistics.median(r['after']['measurement']['wall_seconds']/r['before']['measurement']['wall_seconds'] for r in pairs),
            before_cpu=metric('before','cpu_seconds'), after_cpu=metric('after','cpu_seconds'),
            before_peak_rss=metric('before','process_peak_rss_bytes'), after_peak_rss=metric('after','process_peak_rss_bytes')))
    dump(a.directory / 'summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
