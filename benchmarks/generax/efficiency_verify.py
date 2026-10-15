"""Verify unchanged native scientific outputs across standing benchmark sessions.

Run after timed commands. Both sessions' exact identities and complete output
inventories are checked before comparing scientific records and output bytes.
Wall time, RSS, output paths and command paths are deliberately excluded.
"""
import argparse
import collections
import json
from pathlib import Path
import fair_compare as f


def session(directory, cache):
    protocol = f.read(directory / 'protocol.json')
    data = {d['id']: d for d in protocol['datasets']}
    records = {}
    for row in f.read(directory / 'results.json'):
        if not row['method'].startswith('aioi_'):
            continue
        key = (row['dataset'], row['method'], row['repetition'])
        if key in records:
            raise ValueError('Duplicate measurement')
        expected = f.identity(data[row['dataset']], row['method'], protocol['engines']['aioi'], protocol['config'], protocol['host'], row['repetition'])
        if f.digest(expected) != row['key']:
            raise ValueError('Execution identity differs from session protocol')
        folder = cache / 'runs' / row['key']
        entry = f.cached(folder, expected)
        if entry['measurement']['status'] != row['status']:
            raise ValueError('Cached status differs from report')
        records[key] = row, folder
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    before = session(args.before.resolve(), args.cache.resolve())
    after = session(args.after.resolve(), args.cache.resolve())
    if before.keys() != after.keys():
        raise ValueError('Native dataset/method/repetition sets differ')
    excluded = ['runtime', 'arguments', 'outputs', 'local_msc_profile_seconds', 'git_commit']
    checks = collections.Counter()
    differences = []
    for key in before:
        (old, old_folder), (new, new_folder) = before[key], after[key]
        checks['paired_native_attempts'] += 1
        if old['status'] != new['status'] or new['status'] not in ['success', 'partial']:
            differences.append(dict(pair=key, kind='status', before=old['status'], after=new['status']))
            continue
        checks['verified_output_inventories'] += 2
        a, b = [f.read(folder / 'aioi.run.json') for folder in [old_folder, new_folder]]
        for name in excluded:
            a.pop(name, None)
            b.pop(name, None)
        if a != b:
            differences.append(dict(pair=key, kind='scientific_record', fields=[name for name in set(a) | set(b) if a.get(name) != b.get(name)]))
        else:
            checks['exact_scientific_records'] += 1
        for suffix in ['gene_tree.nwk', 'search.jsonl']:
            if (old_folder / ('aioi.' + suffix)).read_bytes() != (new_folder / ('aioi.' + suffix)).read_bytes():
                differences.append(dict(pair=key, kind=suffix))
            else:
                checks['exact_' + suffix] += 1
        if old['metrics'] != new['metrics'] or old['counted_evaluations'] != new['counted_evaluations']:
            differences.append(dict(pair=key, kind='metrics_or_counted_evaluations'))
        else:
            checks['exact_metrics_and_counts'] += 1
    result = dict(status='verified' if not differences else 'failed', before=str(args.before.resolve()), after=str(args.after.resolve()), excluded_record_fields=excluded, checks=dict(checks), differences=differences)
    f.dump(args.output, result)
    print(json.dumps(result))
    if differences:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
