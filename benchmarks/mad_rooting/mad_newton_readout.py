"""Compare the registered MAD Newton experiment against Brent."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3
import statistics

import numpy as np

from common import scientific_run
from mad_rooting_readout import aggregate, draw, interval, summarize
from mad_speed_readout import load, native_file, paired_wall, verify
from common import dump, sha


def contrast(truth, family_rows, plan):
    lookup = {(r['family'],r['condition']):r for r in family_rows}
    data = np.array([[[lookup[f,c][k] for k in ('root_correct','TP','FP','FN')]
                      for c in ('before_on','aioi_on')] for f in truth])
    rng = np.random.default_rng(plan['statistics']['bootstrap_seed'])
    samples = []
    for stratum in plan['simulation']['strata']:
        ids = [i for i,f in enumerate(truth) if truth[f]['stratum'] == stratum]
        samples.append(rng.choice(ids,(plan['statistics']['bootstrap_draws'],len(ids))))
    draws = data[np.concatenate(samples,axis=1)]
    roots = draws[...,0].mean(axis=1)
    f1 = aggregate(draws,family_axis=1)
    diff = data[:,1,0]-data[:,0,0]
    return dict(root_change=float(diff.mean()), roots_gained=int((diff>0).sum()), roots_lost=int((diff<0).sum()),
                root_change_CI95=interval(roots[:,1]-roots[:,0]),
                F1_change=float(np.diff(aggregate(data))[0]), F1_change_CI95=interval(f1[:,1]-f1[:,0]))


def work_counts(work, main, truth):
    path = work/'profile-cohort.sqlite3'
    status = json.loads((work/'profile-cohort-status.json').read_bytes())
    assert sha(path) == status['sha256']
    profiled = load(path)
    keys = {(f,c,0) for f in truth for c in ('before_on','aioi_on')}
    assert profiled.keys() == keys and status['statuses'] == {'success':len(keys)}
    counts = {}
    for condition in ('before_on','aioi_on'):
        records = [profiled[f,condition,0] for f in truth]
        assert all(r['science'] == main[r['family'],condition,0]['science'] for r in records)
        counts[condition] = {k:statistics.median(r['timing']['counters'][k] for r in records)
                             for k in ('mad_brent_interior_trials','mad_newton_iterations','mad_newton_coordinates')}
        counts[condition]['derivative_seconds'] = statistics.median(
            r['timing']['phases']['mad_branch_derivatives']['inclusive_seconds'] for r in records)
        counts[condition]['brent_seconds'] = statistics.median(
            r['timing']['phases']['branch_brent']['inclusive_seconds'] for r in records)
    return counts


def event_multiset(doc):
    records = Counter()
    for event in doc['reconciliations'][0]['events']:
        fields = {k:v for k,v in event.items() if k!='id'}
        annotations = fields.get('annotations',{})
        species = annotations.get('ordered_species_children',[])
        genes = annotations.get('ordered_gene_children',[])
        # Duplication children on the same species branch are exchangeable.
        if fields['type']=='duplication' and len(species)==len(genes)==2 and species[0]==species[1]:
            fields['annotations'] = annotations | {'ordered_gene_children':sorted(genes)}
        records[json.dumps(fields,sort_keys=True)] += 1
    return records


def gene_lengths(doc):
    tree = next(t for t in doc['trees'] if t['id']=='G')
    nodes = {n['id']:n for n in tree['nodes']}
    return ({i:n['branch_length'] for i,n in nodes.items() if i!=tree['root']},
            set(nodes[tree['root']]['children']))


def candidate_changes(work, truth, main, repetitions):
    counts = Counter()
    deltas = {k:[] for k in ('objective_value','log_sequence','log_reconciliation','log_mad_root_weight','total_evaluations')}
    branch_delta, unrooted_delta = [], []
    with sqlite3.connect(work/'main.sqlite3') as db:
        for f in truth:
            a,b = [main[f,c,0].get('science') for c in ('before_on','aioi_on')]
            if not a or not b:
                continue
            counts['valid_pairs'] += 1
            for key in ('inferred_root','reconciled_root','events','estimate'):
                counts[f'same_{key}'] += a[key] == b[key]
            for k in deltas:
                deltas[k].append(b[k]-a[k] if k=='total_evaluations' else b['scores'][k]-a['scores'][k])
            runs = [json.loads(native_file(db,f,c,0,'aioi.run.json')) for c in ('before_on','aioi_on')]
            docs = [r['outputs']['reconciliation_document'] for r in runs]
            a_h,b_h = [next(t for t in d['trees'] if t['id']=='H') for d in docs]
            counts['same_H'] += a_h == b_h
            counts['same_R_event_records'] += docs[0]['reconciliations'][0]['events'] == docs[1]['reconciliations'][0]['events']
            counts['same_R_events_up_to_symmetric_duplication_order'] += event_multiset(docs[0]) == event_multiset(docs[1])
            (left,left_root),(right,right_root) = map(gene_lengths,docs)
            if left.keys()==right.keys() and left_root==right_root:
                gaps = {k:abs(right[k]-left[k]) for k in left}
                branch_delta.append(max(gaps.values(),default=0.))
                root_gap = abs(sum(right[k]-left[k] for k in left_root))
                unrooted_delta.append(max([root_gap]+[v for k,v in gaps.items() if k not in left_root]))
            trace = native_file(db,f,'aioi_on',0,'aioi.search.jsonl')
            for rep in range(1,repetitions):
                if not main[f,'aioi_on',rep].get('science'):
                    continue
                repeat = json.loads(native_file(db,f,'aioi_on',rep,'aioi.run.json'))
                counts['newton_replicate_matches'] += (
                    scientific_run(repeat)==scientific_run(runs[1])
                    and native_file(db,f,'aioi_on',rep,'aioi.search.jsonl')==trace)
    return dict(counts=counts, paired_deltas={k:dict(min=min(v),median=statistics.median(v),max=max(v),
                                                    lower=sum(x<-1e-6 for x in v))
                                            for k,v in deltas.items() if v},
                branch_lengths=dict(matched_topologies=len(branch_delta),
                                    max_rooted_delta=max(branch_delta,default=None),
                                    max_unrooted_delta=max(unrooted_delta,default=None)))


def run(original, previous, work, dest):
    manifest = json.loads((work/'main-manifest.json').read_bytes())
    status = json.loads((work/'main-status.json').read_bytes())
    assert manifest['newton_candidate'] and sha(work/'main.sqlite3') == status['sha256']
    assert sha(original/'cohort.sqlite3') == manifest['cohort_sha256']
    assert sha(previous/'main.sqlite3') == manifest['previous_results_sha256']
    with sqlite3.connect(original/'cohort.sqlite3') as db:
        truth = {f:json.loads(t) for f,t in db.execute("SELECT id,truth_json FROM families WHERE phase='main' ORDER BY id")}
    assert list(truth) == manifest['families'] and len(truth) == 120
    methods = ['aioi_off','before_on','aioi_on','generax_off','generax_on']
    assert set(methods) == set(manifest['methods'])
    plan = manifest['plan']
    plan['conditions'] = methods
    main = load(work/'main.sqlite3')
    audit = verify(previous,work,truth,main,methods,plan['repetitions'])
    assert not [m for m in audit['mismatches'] if m[1]!='aioi_on']
    summary, family_rows, values = summarize(manifest,truth,main)
    quality = contrast(truth,family_rows,plan)
    medians = {(r['family'],r['condition']):r['wall_seconds'] for r in family_rows}
    wall = paired_wall(medians,truth,plan,'aioi_on','before_on')
    counts = work_counts(work,main,truth)
    changes = candidate_changes(work,truth,main,plan['repetitions'])
    checks = dict(success=status['statuses']=={'success':audit['expected']} and audit['missing']==0,
                  roots=quality['root_change']>=0 and quality['root_change_CI95'][0]>-.03,
                  F1=quality['F1_change']>=0 and quality['F1_change_CI95'][0]>-.03,
                  brent_trials=counts['aioi_on']['mad_brent_interior_trials']<counts['before_on']['mad_brent_interior_trials'],
                  wall=wall['pairs']==len(truth) and wall['ratio_CI95'][1]<1)
    dest.mkdir(parents=True,exist_ok=True)
    dump(dest/'summary.json', dict(summary, quality_delta=quality, paired_wall_newton_over_brent=wall,
                                  work_counts=counts, candidate_changes=changes, admission=checks | {'passed':all(checks.values())},
                                  integrity=audit))
    dump(dest/'manifest.json',manifest | {'results_sha256':status['sha256']})
    with (dest/'family-scores.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(family_rows[0]))
        writer.writeheader()
        writer.writerows(family_rows)
    draw(dest,values,['aioi\nOFF','aioi ON\nBrent','aioi ON\nNewton','GeneRax\nOFF','GeneRax\nON'],
         ['#b5d1e8','#91abc1','#24679b','#f2c8ab','#bc5b25'], 'MAD rooting with Brent and safeguarded Newton')


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    for name in ('original','previous','work','output'):
        parser.add_argument(f'--{name}',type=Path,required=True)
    args=parser.parse_args()
    run(args.original,args.previous,args.work,args.output)
