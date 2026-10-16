#!/usr/bin/env python3
"""Paired serial native history timing; no inference fitting or accuracy claim."""
import argparse
import hashlib
import itertools
import json
import platform
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--repetitions', type=int, default=5)
    args = parser.parse_args()
    if args.directory.exists() or not 1 <= args.repetitions <= 20:
        parser.error('Choose a fresh evidence directory and 1..20 repetitions')
    args.directory.mkdir(parents=True)
    engines = {key: path.resolve() for key, path in
               [('before', args.before), ('after', args.after)]}
    hashes = {key: sha(path) for key, path in engines.items()}
    protocol = {'schema': 'aioi-history-speed-1', 'host': platform.platform(),
                'machine': platform.machine(), 'started_utc': datetime.now(timezone.utc).isoformat(),
                'binary_sha256': hashes, 'benchmark_source_sha256': sha(Path(__file__).with_suffix('.cpp')),
                'runner_sha256': sha(Path(__file__)), 'threads': 1,
                'sizes': [[8, 16], [32, 32], [50, 100]], 'shapes': ['balanced', 'ladder'],
                'models': ['DL', 'DTL', 'DTLX'], 'modes': ['history', 'summed'],
                'rates': {'D': .08, 'T': .04, 'L': .15}, 'eta_DTLX': .3,
                'mapping': 'species[(gene_index*7)%species_count]',
                'detection': '.7+.03*(species_index%8)',
                'origin': 'uniform', 'ascertainment': 'at-least-one',
                'repetitions': args.repetitions, 'warmups_per_process': 1,
                'order': 'serial paired processes; before/after order alternates by case and repetition',
                'process_timeout_seconds': 60,
                'limits': 'fixed operations exclude process startup and document serialization; peak RSS includes both warmup and serialization; no full inference or worst-case performance claim'}
    (args.directory / 'protocol.json').write_text(json.dumps(protocol, indent=2) + '\n')
    summaries = []
    cases = itertools.product(protocol['modes'], protocol['sizes'], protocol['shapes'], protocol['models'])
    for case, (mode, (ns, ng), shape, model) in enumerate(cases):
        records = {'before': [], 'after': []}
        for repetition in range(args.repetitions):
            order = ['before', 'after'] if (case + repetition) % 2 == 0 else ['after', 'before']
            for engine in order:
                command = [str(engines[engine]), mode, str(ns), str(ng), shape, model, '1']
                result = subprocess.run(command, capture_output=True, text=True, timeout=60)
                prefix = args.directory / f'{case:02d}-{repetition}-{engine}'
                prefix.with_suffix('.stdout').write_text(result.stdout)
                prefix.with_suffix('.stderr').write_text(result.stderr)
                assert result.returncode == 0, (command, result.returncode, result.stderr)
                record = json.loads(result.stdout)
                record.update(command=command, measured_utc=datetime.now(timezone.utc).isoformat())
                records[engine].append(record)
            before, after = records['before'][-1], records['after'][-1]
            for field in ['score', 'replayed', 'document_sha256']:
                assert before[field] == after[field], (case, field, before[field], after[field])
        summary = {'mode': mode, 'species': ns, 'genes': ng, 'shape': shape, 'model': model,
                   'score': records['before'][0]['score'],
                   'document_sha256': records['before'][0]['document_sha256']}
        for engine in engines:
            summary[engine] = {'median_seconds': statistics.median(r['samples_seconds'][0] for r in records[engine]),
                               'median_primary_seconds': statistics.median(r['primary_seconds'][0] for r in records[engine]),
                               'median_secondary_seconds': statistics.median(r['secondary_seconds'][0] for r in records[engine]),
                               'median_peak_rss_bytes': statistics.median(r['peak_rss_bytes'] for r in records[engine]),
                               'records': records[engine]}
        summary['ratio_after_before'] = summary['after']['median_seconds'] / summary['before']['median_seconds']
        summaries.append(summary)
        (args.directory / 'results.json').write_text(json.dumps(summaries, indent=2) + '\n')
        print(json.dumps({key: value for key, value in summary.items() if key not in engines}), flush=True)
    assert {key: sha(path) for key, path in engines.items()} == hashes, 'Executables changed during timing'
    result = {'status': 'passed', 'cases': len(summaries),
              'paired_processes': len(summaries) * args.repetitions * 2,
              'exact_score_replay_document_pairs': len(summaries) * args.repetitions,
              'history_ratio_range': [min(s['ratio_after_before'] for s in summaries if s['mode'] == 'history'),
                                      max(s['ratio_after_before'] for s in summaries if s['mode'] == 'history')],
              'cases_summary': [{key: (value['median_seconds'] if key in engines else value)
                                 for key, value in s.items()} for s in summaries]}
    (args.directory / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'cases_summary'}))


if __name__ == '__main__':
    main()
