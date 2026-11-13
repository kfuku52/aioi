"""Verify the paired MAD rerun and render the five-condition comparison."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics

from jsonschema import Draft202012Validator
import numpy as np

from common import scientific_run
from mad_rooting_readout import draw, interval, summarize
from common import dump, sha


def load(path):
    with sqlite3.connect(path) as db:
        return {(r['family'], r['condition'], r['repetition']): r
                for raw, in db.execute('SELECT record_json FROM results') for r in [json.loads(raw)]}


def native_file(db, family, condition, rep, filename):
    packed, = db.execute('SELECT gzip FROM files WHERE family=? AND method=? AND path=?',
                         (family, f'{condition}:{rep}', f'output/{filename}')).fetchone()
    return gzip.decompress(packed)


def verify(original, work, truth, rows, methods, repetitions):
    original_rows = load(original/'main.sqlite3')
    expected = {(f,c,r) for f in truth for c in methods for r in range(repetitions)}
    assert rows.keys() <= expected
    blobs = 0
    pairs = Counter()
    mismatches = []
    repo = Path(__file__).resolve().parents[2]
    validator = Draft202012Validator(json.loads((repo/'schemas/run.schema.json').read_bytes()))
    with sqlite3.connect(work/'main.sqlite3') as db, sqlite3.connect(original/'main.sqlite3') as old:
        assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        for packed, size, digest in db.execute('SELECT gzip,size,sha256 FROM files'):
            raw = gzip.decompress(packed)
            assert len(raw) == size and hashlib.sha256(raw).hexdigest() == digest
            blobs += 1
        for (family, condition, rep), row in rows.items():
            previous_condition = 'aioi_on' if condition == 'before_on' else condition
            previous = original_rows[family,previous_condition,rep]
            assert row['input_sha256'] == previous['input_sha256']
            if row['status'] != previous['status'] or row.get('science') != previous.get('science'):
                mismatches.append((family,condition,rep,'scored-output'))
            elif row.get('science'):
                pairs['scored_output'] += 1
            if not row.get('science') or condition.startswith('generax_'):
                continue
            newrun = json.loads(native_file(db,family,condition,rep,'aioi.run.json'))
            validator.validate(newrun)
            pairs['native_schema'] += 1
            baseline = json.loads(native_file(old,family,previous_condition,rep,'aioi.run.json'))
            if scientific_run(newrun) != scientific_run(baseline):
                mismatches.append((family,condition,rep,'native-science'))
            else:
                pairs['native_science'] += 1
            if native_file(db,family,condition,rep,'aioi.search.jsonl') != native_file(old,family,previous_condition,rep,'aioi.search.jsonl'):
                mismatches.append((family,condition,rep,'search-trace'))
            else:
                pairs['search_trace'] += 1
    return dict(expected=len(expected), present=len(rows), missing=len(expected-rows.keys()),
                exact=pairs, mismatches=mismatches, verified_raw_blobs=blobs)


def profiles(work, branch_detail=False):
    labels = [('before_off','profile-before','aioi_off'),
              ('before_on','profile-before','aioi_on'), ('after_on','profile-after','aioi_on')]
    result = {}
    snapshots = {}
    phases = ['run','branch_optimization','mad_branch_trial','mad_root_weights','edge_evaluate','edge_derivatives']
    if branch_detail:
        phases += ['branch_newton','branch_endpoint_checks','branch_brent','branch_brent_endpoint',
                   'branch_coordinate_verify','edge_prepare']
    for label, name, condition in labels:
        db_path = work/f'{name}.sqlite3'
        if branch_detail:
            assert sha(db_path) == json.loads((work/f'{name}-status.json').read_bytes())['sha256']
        rows = [r for r in load(db_path).values() if r['condition'] == condition]
        assert len(rows) == 8 and all(r['status'] == 'success' for r in rows)
        if branch_detail:
            assert all(r['matches_original_science'] for r in rows)
        timings = [r['timing']['phases'] for r in rows]
        snapshots[label] = {r['family']:r['timing']['phases'] for r in rows}
        result[label] = {phase:{field:statistics.median(t[phase][field] for t in timings)
                                for field in ['calls','inclusive_seconds']}
                         for phase in phases}
        result[label]['branch_mad_run_fraction_median'] = statistics.median(
            t['mad_branch_trial']['inclusive_seconds']/t['run']['inclusive_seconds'] for t in timings)
        result[label]['branch_trial_calls_median'] = statistics.median(
            t['edge_evaluate']['calls']+t['edge_derivatives']['calls'] for t in timings)
    if branch_detail:
        def components(timing):
            t = {p:timing[p]['inclusive_seconds'] for p in phases}
            scalar = t['branch_newton'] + t['branch_endpoint_checks'] + t['branch_brent']
            return dict(run=t['run'], branches=t['branch_optimization'],
                        scalar_except_mad=scalar-t['mad_branch_trial'], trial_mad=t['mad_branch_trial'],
                        branch_verification=t['branch_coordinate_verify'],
                        other_branch=t['branch_optimization']-scalar-t['branch_coordinate_verify'],
                        outside_branch=t['run']-t['branch_optimization'])

        def delta(left, right):
            a,b = snapshots[left],snapshots[right]
            assert a.keys() == b.keys()
            pairs = [(components(a[f]),components(b[f])) for f in a]
            return {k:statistics.median(x[k]-y[k] for x,y in pairs) for k in pairs[0][0]}

        result['paired_median_seconds'] = dict(
            before_on_minus_off=delta('before_on','before_off'), after_minus_before_on=delta('after_on','before_on'))
    return result


def paired_wall(medians, truth, plan, left, right):
    ratios = {f: medians[f,left]/medians[f,right] for f in truth
              if medians[f,left] is not None and medians[f,right] is not None}
    if not ratios:
        return dict(pairs=0, median_ratio=None, ratio_CI95=None)
    rng = np.random.default_rng(plan['statistics']['bootstrap_seed'])
    draws = []
    for stratum in plan['simulation']['strata']:
        values = [v for f,v in ratios.items() if truth[f]['stratum'] == stratum]
        draws.append(rng.choice(values, (plan['statistics']['bootstrap_draws'], len(values))))
    return dict(pairs=len(ratios), median_ratio=statistics.median(ratios.values()),
                ratio_CI95=interval(np.median(np.concatenate(draws, axis=1), axis=1)))


def run(original, work, dest, previous=None):
    manifest = json.loads((work/'main-manifest.json').read_bytes())
    status = json.loads((work/'main-status.json').read_bytes())
    assert sha(work/'main.sqlite3') == status['sha256']
    assert sha(original/'cohort.sqlite3') == manifest['cohort_sha256']
    assert sha(original/'main.sqlite3') == manifest['original_results_sha256']
    with sqlite3.connect(original/'cohort.sqlite3') as db:
        truth = {f:json.loads(t) for f,t in db.execute("SELECT id,truth_json FROM families WHERE phase='main' ORDER BY id")}
    assert list(truth) == manifest['families'] and len(truth) == 120
    methods = ['aioi_off','before_on','aioi_on','generax_off','generax_on']
    assert set(methods) == set(manifest['methods'])
    manifest['plan']['conditions'] = methods
    rows = load(work/'main.sqlite3')
    assert Counter(r['status'] for r in rows.values()) == status['statuses']
    if previous:
        assert sha(previous/'main.sqlite3') == manifest['previous_results_sha256']
    audit = verify(previous or original, work, truth, rows, methods, manifest['plan']['repetitions'])
    summary, family_rows, values = summarize(manifest, truth, rows)
    medians = {(r['family'],r['condition']):r['wall_seconds'] for r in family_rows}
    optimized = paired_wall(medians, truth, manifest['plan'], 'aioi_on', 'before_on')
    median = optimized['median_ratio']
    summary['optimized_over_old_on_wall'] = dict(optimized, reduction=1-median if median is not None else None)
    summary['old_on_over_new_off_wall'] = paired_wall(medians, truth, manifest['plan'], 'before_on', 'aioi_off')
    if previous:
        native_expected = len(truth) * manifest['plan']['repetitions'] * sum(not c.startswith('generax_') for c in methods)
        exact = (not audit['missing'] and not audit['mismatches']
                 and audit['exact']['scored_output'] == audit['expected']
                 and all(audit['exact'][k] == native_expected for k in ['native_schema','native_science','search_trace'])
                 and status['statuses'] == {'success':audit['expected']})
        faster = optimized['pairs'] == len(truth) and optimized['ratio_CI95'][1] < 1
        summary['admission'] = dict(exact_science=exact, faster_wall=faster, passed=exact and faster)
        summary['pilot_checks'] = json.loads((work/'pilot-audit.json').read_bytes())
    dest.mkdir(parents=True,exist_ok=True)
    dump(dest/'summary.json', dict(summary, integrity=audit, profiles=profiles(work, previous is not None)))
    dump(dest/'manifest.json', manifest | {'results_sha256':status['sha256']})
    with (dest/'family-scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(family_rows[0]))
        writer.writeheader()
        writer.writerows(family_rows)
    draw(dest,values,['aioi\nOFF','aioi ON\nBefore','aioi ON\nOptimized','GeneRax\nOFF','GeneRax\nON'],
         ['#b5d1e8','#91abc1','#24679b','#f2c8ab','#bc5b25'], 'MAD rooting before and after optimization')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--previous', type=Path)
    args = parser.parse_args()
    run(args.original,args.work,args.output,args.previous)
