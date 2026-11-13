"""Sealed paired four-condition MAD experiment with compressed output storage."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import tempfile
import traceback

import numpy as np
from common import command, validate
from common import capture, init_db, THREADS
from common import execute
from metrics import native_history
from events import generax_events, native_events, truth_events
from common import forward, newick, sequences, species
from common import engine, cpu_name
from common import dump, sha
from trees import canonical_split, nj_start, parse, summary


HERE = Path(__file__).resolve().parent
PLAN = HERE / 'mad-rooting-plan-v1.json'


def assign_lengths(tree, variable, rng, design):
    def age(node):
        children = node['children']
        if not children:
            return 0.
        ages = [age(child) for child in children]
        height = max(a + child['length'] for a, child in zip(ages, children))
        for a, child in zip(ages, children):
            child['length'] = height - a
        return height

    age(tree)
    depths = []
    edges = []
    sigma = design['lognormal_rate_sigma']

    def visit(node, depth):
        if not node['children']:
            depths.append(depth)
        for child in node['children']:
            if variable:
                child['length'] *= rng.lognormal(-sigma**2 / 2, sigma)
            edges.append(child)
            visit(child, depth + child['length'])

    visit(tree, 0.)
    scale = design['mean_root_tip_substitutions'] / np.mean(depths)
    for edge in edges:
        edge['length'] *= scale
    return float(np.std(depths) / np.mean(depths))


def prepare(work, binaries):
    work.mkdir(parents=True, exist_ok=False)
    plan = json.loads(PLAN.read_bytes())
    design = plan['simulation']
    path = work / 'cohort.sqlite3'
    low, high = design['genes']
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE families(id TEXT PRIMARY KEY, phase TEXT, input_json TEXT, truth_json TEXT)')
        for index in range(plan['families'] + plan['warmup_families']):
            phase = 'main' if index < plan['families'] else 'pilot'
            family = f'{phase}-{index:03d}'
            stratum = design['strata'][index % 2]
            seed = plan['seed'] + 1000 * index
            rng = np.random.default_rng(seed)
            sp = species(index // 2)
            for attempt in range(10000):
                tree, events, mapping, origin = forward(sp, design['rates'], rng)
                if low <= len(mapping) <= high and len(set(mapping.values())) >= design['minimum_covered_species']:
                    break
            else:
                raise RuntimeError(f'Simulation admission exhausted for {family}')
            cv = assign_lengths(tree, stratum == 'rate_variable', np.random.default_rng(seed + 301), design)
            seq = sequences(tree, design['sites'], np.random.default_rng(seed + 701))
            initial = nj_start(seq, seed + 991)
            inputs = dict(species_tree=sp, initial=initial, mapping=mapping,
                          alignment=''.join(f'>{g}\n{s}\n' for g, s in sorted(seq.items())))
            expected = truth_events(sp, {'events': events}, [])
            truth = dict(tree=newick(tree), T2=expected['T2'], events=events, origin=origin,
                         seed=seed, attempts=attempt + 1, stratum=stratum, true_root_tip_cv=cv)
            db.execute('INSERT INTO families VALUES(?,?,?,?)', (family, phase, json.dumps(inputs), json.dumps(truth)))
    engines = {name: engine(path) for name, path in binaries.items()}
    assert all(item['available'] for item in engines.values())
    sources = [Path(__file__).resolve(), PLAN, *(HERE / file for file in [
        'common.py', 'events.py', 'metrics.py', 'trees.py']),
        *(HERE.parent / 'generax' / file for file in ['event_confidence_study.py', 'fair_compare.py'])]
    dump(work / 'manifest.json', dict(plan=plan, cohort_sha256=sha(path),
         source_sha256={str(p): sha(p) for p in sources}, engines=engines,
         prepared_at=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
         cpu=cpu_name(),
         numpy=np.__version__, thread_environment=THREADS))


def history_tree(history):
    """Project XML history to observed genes by pruning loss and unary nodes."""
    def visit(node):
        if node in history.leaf_gene:
            return history.leaf_gene[node]
        children = [clade for c in history.children[node] if (clade := visit(c))]
        if len(children) == 2:
            return '(' + ','.join(children) + ')'
        return children[0] if children else None

    return visit(history.root) + ';'


def score(out, method, mad, inputs, truth, *, substitution='JC'):
    if method == 'aioi_DTL':
        record = json.loads((out / 'aioi.run.json').read_bytes())
        model = record['model']
        values = record['scores']
        assert model['reconciliation'] == 'DTL' and model['substitution'] == substitution
        assert model['parameter_mode'] == 'ml' and model['criterion'] == ('mad_weighted_joint_tree' if mad else 'ml')
        assert record['runtime']['threads'] == 1 and record['search']['root_search_mode'] == 'all'
        assert record['search']['root_candidates'] > 0
        assert values['feasible'] and ('log_mad_root_weight' in values) == mad
        assert abs(values['objective_value'] - sum(values.get(k, 0) for k in [
            'log_sequence', 'log_reconciliation', 'log_parameter_prior', 'log_mad_root_weight'])) < 1e-7
        evaluations = (record['search']['evaluations'] + record['search']['final_verification_evaluations']
                       + (record['parameter_diagnostics'] or {}).get('diagnostic_evaluations', 0))
        assert evaluations <= 500000 and record['reconciliation_state']['mapping'] == inputs['mapping']
        assert record['traceback']['max_absolute_replay_difference'] <= record['traceback']['verification_tolerance']
        doc = record['outputs']['reconciliation_document']
        history = native_history(doc, inputs['mapping'])
        predicted = native_events(doc)['T2']
        estimate = (out / 'aioi.gene_tree.nwk').read_text()
    else:
        parsed = validate(out, method, inputs['mapping'])
        history, estimate, values = parsed['history'], parsed['tree'], parsed['scores']
        prefix = out / 'generax/reconciliations/family'
        predicted = generax_events(prefix.with_name('family_reconciliated.xml'),
                                   prefix.with_name('family_eventCounts.txt'))['T2']
        evaluations = None
    true_tree = summary(parse(truth['tree']))
    fitted = summary(parse(estimate))
    reconciled = summary(parse(history_tree(history)))
    assert fitted[0] == reconciled[0] == true_tree[0] == set(inputs['mapping'])
    assert fitted[2] == reconciled[2], 'Reconciliation changed the unrooted topology'
    before = summary(parse(inputs['initial']))
    expected, observed = Counter(truth['T2']), Counter(predicted)
    return dict(root_correct=fitted[3] == true_tree[3], initial_root_correct=before[3] == true_tree[3],
                inferred_root=fitted[3], reconciled_root=reconciled[3], true_root=true_tree[3],
                reconciled_root_correct=reconciled[3] == true_tree[3], topology_exact=fitted[2] == true_tree[2],
                TP=sum((expected & observed).values()), FP=sum((observed - expected).values()),
                FN=sum((expected - observed).values()), events=sorted(predicted),
                unrooted_rf=len(fitted[2] ^ true_tree[2]), estimate=estimate, scores=values,
                total_evaluations=evaluations)


def run(work, phase):
    manifest = json.loads((work / 'manifest.json').read_bytes())
    plan = manifest['plan']
    assert all(sha(Path(p)) == value for p, value in manifest['source_sha256'].items())
    assert sha(work / 'cohort.sqlite3') == manifest['cohort_sha256']
    assert all(engine(Path(e['path'])) == e for e in manifest['engines'].values())
    with sqlite3.connect(work / 'cohort.sqlite3') as db:
        rows = db.execute('SELECT id,input_json,truth_json FROM families WHERE phase=? ORDER BY id', (phase,)).fetchall()
    db = init_db(work / f'{phase}.sqlite3')
    counts = Counter()
    for index, (family, raw_inputs, raw_truth) in enumerate(rows):
        inputs, truth = json.loads(raw_inputs), json.loads(raw_truth)
        repetitions = plan['repetitions'] if phase == 'main' else 1
        for rep in range(repetitions):
            conditions = plan['conditions']
            start = (index + rep) % len(conditions)
            for condition in conditions[start:] + conditions[:start]:
                name, switch = condition.split('_')
                mad = switch == 'on'
                method = 'aioi_DTL' if name == 'aioi' else 'GeneRax_DTL'
                binary = Path(manifest['engines'][name]['path'])
                with tempfile.TemporaryDirectory(prefix='aioi-mad-bench-') as temp:
                    root = Path(temp)
                    inp, out = root / 'inputs', root / 'output'
                    inp.mkdir()
                    texts = {'species.nwk': inputs['species_tree'], 'initial.nwk': inputs['initial'],
                             'alignment.fasta': inputs['alignment'], 'mapping.json': json.dumps(inputs['mapping']),
                             'mapping.tsv': 'gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g,s in sorted(inputs['mapping'].items()))}
                    for filename, content in texts.items():
                        (inp / filename).write_text(content)
                    argv = command(method, binary, inp, out, model='JC')
                    if name == 'generax':
                        argv.append('--unrooted-gene-tree')
                    if mad:
                        argv.append('--mad-rooting')
                    measurement = execute(argv, root, plan['limits']['wall_seconds'], env=dict(os.environ, **THREADS))
                    exit_code = measurement['exit_code']
                    status = ('timeout' if measurement['timed_out'] else 'success' if exit_code == 0
                              else 'partial' if name == 'aioi' and exit_code == 6 else 'failed')
                    if measurement['peak_RSS_bytes'] > plan['limits']['rss_postcheck_bytes']:
                        status = 'memory-budget-exceeded'
                    result = dict(family=family, stratum=truth['stratum'], condition=condition, repetition=rep,
                                  status=status, measurement=measurement, true_T2=len(truth['T2']),
                                  input_sha256={filename: sha(inp / filename) for filename in texts})
                    if status in ('success', 'partial'):
                        try:
                            result['science'] = score(out, method, mad, inputs, truth)
                        except Exception:
                            result.update(status='validation-failed', error=traceback.format_exc())
                    key = f'{condition}:{rep}'
                    capture(db, family, key, root)
                    db.execute('INSERT INTO results VALUES(?,?,?)', (family, key, json.dumps(result)))
                    db.commit()
                    counts[result['status']] += 1
                    if result['status'] != 'success':
                        print(json.dumps(result), flush=True)
        if index % 10 == 0 or index + 1 == len(rows):
            print(json.dumps(dict(phase=phase, complete_families=index + 1, statuses=dict(counts))), flush=True)
    assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    db.close()
    assert sha(work / 'cohort.sqlite3') == manifest['cohort_sha256']
    assert all(engine(Path(e['path'])) == e for e in manifest['engines'].values())
    dump(work / f'{phase}-status.json', dict(counts=counts, results_sha256=sha(work / f'{phase}.sqlite3')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['prepare', 'pilot', 'main'])
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--aioi', type=Path)
    parser.add_argument('--generax', type=Path)
    args = parser.parse_args()
    if args.phase == 'prepare':
        if not args.aioi or not args.generax:
            parser.error('prepare requires --aioi and --generax')
        prepare(args.work, dict(aioi=args.aioi, generax=args.generax))
    else:
        run(args.work, args.phase)
