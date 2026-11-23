"""Independent post-measurement audit of the common benchmark and cache.

DendroPy RF/schema validation only, never run concurrently with timed commands.
The native inference implementation is unchanged by this benchmark facility.
"""
import argparse
import collections
import json
import math
from pathlib import Path
import re
import statistics

import dendropy
from dendropy.calculate import treecompare
import jsonschema

import fair_compare as f


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    o = p.parse_args()
    base = o.directory.resolve()
    proto, rows, result = [f.read(base / name) for name in ['protocol.json', 'results.json', 'summary.json']]
    data = {d['id']: d for d in proto['datasets']}
    cfg = proto['config']
    assert len(rows) == len(data) * 5 * cfg['repetitions']
    assert len({(r['dataset'], r['method'], r['repetition']) for r in rows}) == len(rows)
    checks = collections.Counter()
    schema = f.read(f.ROOT / 'schemas/run.schema.json')
    for r in rows:
        d = data[r['dataset']]
        engine = proto['engines'][r['method'].split('_')[0]]
        if not engine['available']:
            assert r['status'] == 'unavailable'
            continue
        key = f.identity(d, r['method'], engine, cfg, proto['host'], r['repetition'])
        if f.digest(key) != r['key'] and 'families_config' in key:
            # Archived early session: independently verify its config below.
            del key['families_config']
        assert f.digest(key) == r['key']
        if r['status'] in ['missing', 'cache-error']:
            continue
        folder = o.cache.resolve() / 'runs' / r['key']
        entry = f.cached(folder, key)
        for field, value in entry['measurement'].items():
            if field != 'status':
                assert r[field] == value, (r['key'], field)
        checks['complete_cache_inventories'] += 1
        if proto['host']['platform'].startswith('Linux-'):
            stats = (folder / 'resource.time').read_text()
            rss = re.search(r'^\s*Maximum resident set size \(kbytes\):\s*(\d+)\s*$', stats, re.MULTILINE)
            peak_bytes = int(rss[1]) * 1024 if rss else None
        else:
            err = (folder / 'stderr.log').read_text()
            rss = re.search(r'([0-9]+)\s+maximum resident set size', err)
            peak_bytes = int(rss[1]) if rss else None
        if peak_bytes is None:
            # Killing the Linux process group at its deadline can interrupt GNU time's report.
            assert proto['host']['platform'].startswith('Linux-') and entry['measurement']['status'] == 'timeout'
            assert r['resource_fallback'] and r['process_peak_rss_bytes'] is None
            checks['timeout_without_peak_rss'] += 1
        else:
            assert peak_bytes == r['process_peak_rss_bytes']
            checks['exact_process_peak_rss'] += 1
        args = f.read(folder / 'command.json')
        expected = f.command(d, r['method'], Path(engine['path']), cfg, folder)
        if entry['provenance']['kind'] in ['historical-import', 'verified-cache-import']:
            expected = f.command(d, r['method'], Path(engine['path']), cfg, Path(entry['provenance']['source']))
        if r['method'].startswith('GeneRax'):
            expected[expected.index('--families') + 1] = args[args.index('--families') + 1]
            actual_config = (folder / 'input-config/families.txt').read_text()
            assert f"alignment = {d['paths']['alignment']}" in actual_config
            assert f"starting_gene_tree = {d['paths']['initial']}" in actual_config
            assert 'subst_model = JC\n' in actual_config
            mapping_line = re.search(r'^mapping = (.*)$', actual_config, re.MULTILINE)
            assert mapping_line and actual_config == f.families_text(d, mapping_line[1])
            assert (folder / 'input-config/mapping.link').read_text() == d['mapping_link']
        assert args == expected
        checks['command_contracts'] += 1
        if r['metrics'] is None:
            assert r['status'] not in ['success', 'partial']
            continue
        assert r['status'] in ['success', 'partial'] and r['finished_before_deadline']
        if r['method'].startswith('aioi'):
            record = f.read(folder / 'aioi.run.json')
            jsonschema.validate(record, schema)
            assert record['model']['reconciliation'] == r['method'].split('_')[1]
            assert record['model']['eta'] == r['eta']
            assert record['runtime']['threads'] == 1
            assert record['search']['evaluations'] <= cfg['aioi_total_cap'] - 29
            count = record['search']['evaluations'] + 1 + (record['parameter_diagnostics'] or {}).get('diagnostic_evaluations', 0)
            assert count == r['counted_evaluations'] <= cfg['aioi_total_cap']
            trace = [json.loads(v) for v in (folder / 'aioi.search.jsonl').read_text().splitlines()]
            ordinary = trace
            terminal = record.get('terminal_nni', {})
            if terminal.get('applied'):
                ordinary = trace[:-1]
                assert trace[-1]['action'] == 'terminal-nni' and ordinary
                assert abs(ordinary[-1]['objective'] - terminal['ordinary_objective']) < 1e-7
                assert trace[-1]['evaluation'] == record['search']['evaluations']
                assert abs(trace[-1]['selection_objective'] - terminal['selection_joint']) < 1e-7
                assert terminal['selection_joint'] >= terminal['initial_best_root_joint'] - 1e-7
                joint = terminal['log_sequence_circulation'] + record['scores']['log_reconciliation']
                assert abs(joint - terminal['selection_joint']) < 1e-7
            assert all(b['evaluation'] >= a['evaluation'] for a, b in zip(trace, trace[1:]))
            assert all(b['objective'] >= a['objective'] - 1e-7 for a, b in zip(ordinary, ordinary[1:]))
            assert abs(trace[-1]['objective'] - r['objective']) < 1e-7
            if r['method'] == 'aioi_DTLX' and d['eta_true'] is not None:
                assert r['eta_absolute_error'] == abs(r['eta'] - d['eta_true'])
            else:
                assert r['eta_absolute_error'] is None
            checks['native_schema_budget_trace'] += 1
        else:
            assert r['eta'] is None and r['eta_absolute_error'] is None
            f.outputs(folder, r['method'], cfg)
            checks['generax_model_rate_contract'] += 1
        for rooted, field in [(False, 'unrooted_rf'), (True, 'rooted_rf')]:
            ns = dendropy.TaxonNamespace()
            kw = dict(schema='newick', taxon_namespace=ns, rooting='force-rooted' if rooted else 'force-unrooted')
            truth = dendropy.Tree.get(path=d['paths']['truth'], **kw)
            inferred = dendropy.Tree.get(path=r['tree_path'], **kw)
            actual = treecompare.symmetric_difference(truth, inferred)
            assert actual == r['metrics'][field], (r['dataset'], r['method'], field)
            checks['independent_RF'] += 1
    # Independently check the denominator and family weighting used in the table.
    grouped = collections.defaultdict(dict)
    for r in rows:
        grouped[r['dataset'], r['repetition']][r['method']] = r
    common = {pair: values for pair, values in grouped.items() if all(values[m]['metrics'] is not None for m in f.METHODS)}
    assert len(common) == result['common_pairs']
    for method, reported in zip(f.METHODS, result['methods']):
        per_family = collections.defaultdict(list)
        for (identifier, _), values in common.items():
            per_family[data[identifier]['family']].append(values[method]['metrics']['unrooted_rf_normalized'])
        actual = statistics.mean(statistics.mean(v) for v in per_family.values()) if per_family else None
        assert actual == reported['unrooted_rf_normalized']
        checks['independent_family_means'] += 1
    f.dump(o.output, dict(status='verified', checks=dict(checks), rows=len(rows), datasets=len(data),
                         statuses=dict(collections.Counter(r['status'] for r in rows)),
                         reused=sum(r['reused'] for r in rows), protocol_sha256=f.sha(base / 'protocol.json')))
    print(json.dumps(dict(status='verified', checks=dict(checks))))


if __name__ == '__main__':
    main()
