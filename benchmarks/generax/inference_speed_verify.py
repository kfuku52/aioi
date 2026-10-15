"""Post-timing audit of paired whole-inference outputs; never run during timing."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import random
import re
import statistics

import jsonschema
import fair_compare as f


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    assert not a.output.exists(), 'Preserve previous evidence'
    protocol = f.read(a.directory / 'protocol.json')
    source = f.read(a.source / 'protocol.json')
    assert f.sha(a.source / 'protocol.json') == protocol['source_protocol_sha256']
    assert f.datasets(source['config']) == source['datasets']
    families = collections.defaultdict(list)
    for d in source['datasets']:
        if d['sites'] == 500:
            families[d['family']].append(d)
    selected = [min(values, key=lambda d: d['id']) for _, values in sorted(families.items())]
    assert selected == protocol['datasets'] and len(selected) == 20
    assert {k: f.engine(Path(v['path'])) for k, v in protocol['engines'].items()} == protocol['engines']
    assert f.sha(Path(__file__).with_name('inference_speed.py')) == protocol['helper_sha256']
    fields = ['scores', 'model', 'search', 'solver', 'parameter_diagnostics', 'outputs',
              'reconciliation_state', 'reconciliation_state_sha256', 'dtlx_initialization',
              'root_support', 'seed_diagnostics', 'substitution_Q', 'msc_eta', 'model_id',
              'status', 'exit_code', 'warnings']
    schema = f.read(f.ROOT / 'schemas/run.schema.json')
    rows = f.read(a.directory / 'results.json')
    assert len(rows) == 720
    checks = collections.Counter()
    groups = collections.defaultdict(dict)
    source_rows = f.read(a.source / 'results.json')
    for row in rows:
        measurement = row['measurement']
        assert measurement['status'] == 'success' and measurement['exit_code'] == 0
        assert not measurement['resource_fallback'] and measurement['finished_before_deadline']
        folder = Path(measurement['folder'])
        argv = f.read(folder / 'command.json')
        original = next(r for r in source_rows if r['dataset'] == row['dataset'] and r['method'] == row['model'] and r['repetition'] == 0)
        expected = f.read(Path(original['folder']) / 'command.json')
        expected[0] = protocol['engines'][row['engine']]['path']
        expected[expected.index('--prefix') + 1] = str(folder / 'aioi')
        assert argv == expected and '--profile-timing' not in argv
        run = f.read(folder / 'aioi.run.json')
        jsonschema.validate(run, schema)
        count = run['search']['evaluations'] + 1 + run['parameter_diagnostics']['diagnostic_evaluations']
        assert count <= source['config']['aioi_total_cap']
        assert run['runtime']['threads'] == 1
        assert run['scores']['objective_value'] == sum(run['scores'][name] for name in ['log_sequence', 'log_reconciliation', 'log_parameter_prior'])
        encoded = json.dumps({name: run[name] for name in fields}, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        assert hashlib.sha256(encoded).hexdigest() == row['scientific_sha256']
        for name, suffix in [('tree_sha256', '.gene_tree.nwk'), ('trace_sha256', '.search.jsonl')]:
            assert f.sha(folder / ('aioi' + suffix)) == row[name]
        rss = re.search(r'([0-9]+)\s+maximum resident set size', (folder / 'stderr.log').read_text())
        assert rss and int(rss[1]) == measurement['process_peak_rss_bytes']
        groups[row['dataset'], row['model'], row['repetition']][row['engine']] = row
        checks['schema_budget_command_score_inventory_rss'] += 1
    log_ratios = collections.defaultdict(list)
    measured_pairs = 0
    for (_, _, repetition), pair in groups.items():
        assert set(pair) == {'before', 'after'}
        for field in ['scientific_sha256', 'tree_sha256', 'trace_sha256']:
            assert pair['before'][field] == pair['after'][field]
        if repetition >= 0:
            measured_pairs += 1
            ratio = pair['after']['measurement']['wall_seconds'] / pair['before']['measurement']['wall_seconds']
            log_ratios[pair['before']['family']].append(math.log(ratio))
    assert measured_pairs == 300 and len(groups) == 360
    means = [statistics.mean(v) for v in log_ratios.values()]
    rng = random.Random(2026101503)
    bootstrap = sorted(math.exp(statistics.mean(rng.choices(means, k=len(means)))) for _ in range(5000))
    summary = f.read(a.directory / 'summary.json')
    assert math.exp(statistics.mean(means)) == summary['family_geometric_wall_ratio']
    assert [bootstrap[124], bootstrap[4874]] == summary['exploratory_family_bootstrap_95_interval']
    output = dict(status='verified', measured_processes=600, warmups=120, exact_pairs=300,
                  checks=dict(checks), all_112_frozen_input_inventories_verified=True,
                  exploratory_family_ratio=summary['family_geometric_wall_ratio'],
                  exploratory_95_interval=summary['exploratory_family_bootstrap_95_interval'])
    f.dump(a.output, output)
    print(json.dumps(output))


if __name__ == '__main__':
    main()
