"""Matched-family statistics and scientific plots for the sealed MAD study."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter
import numpy as np
from common import dump, sha


LABELS = ['aioi\nOFF', 'aioi\nON', 'GeneRax\nOFF', 'GeneRax\nON']
COLORS = ['#b5d1e8', '#24679b', '#f2c8ab', '#bc5b25']


def normalize_command(record):
    argv = record['measurement']['argv']
    prefix = Path(argv[argv.index('--prefix') + 1])
    scratch = str(prefix.parents[1])
    return [arg.replace(scratch, '<scratch>') for arg in argv if arg != '--mad-rooting']


def aggregate(calls, family_axis=0):
    tp, fp, fn = np.moveaxis(calls[..., 1:4].sum(axis=family_axis), -1, 0)
    denom = 2 * tp + fp + fn
    return np.divide(2 * tp, denom, out=np.zeros_like(denom, dtype=float), where=denom != 0)


def interval(draws):
    values = np.asarray(draws)
    values = values[np.isfinite(values)]
    return [float(x) for x in np.quantile(values, [.025, .975])] if len(values) else None


def read(work):
    manifest = json.loads((work / 'manifest.json').read_bytes())
    plan = manifest['plan']
    path = work / 'main.sqlite3'
    status = json.loads((work / 'main-status.json').read_bytes())
    assert sha(path) == status['results_sha256']
    assert sha(work / 'cohort.sqlite3') == manifest['cohort_sha256']
    with sqlite3.connect(work / 'cohort.sqlite3') as db:
        truth = {f: json.loads(t) for f, t in db.execute("SELECT id,truth_json FROM families WHERE phase='main' ORDER BY id")}
    assert len(truth) == plan['families'] and len({t['seed'] for t in truth.values()}) == len(truth)
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        rows = [json.loads(r) for r, in db.execute('SELECT record_json FROM results')]
        blobs = 0
        for packed, length, digest in db.execute('SELECT gzip,size,sha256 FROM files'):
            raw = gzip.decompress(packed)
            assert len(raw) == length and hashlib.sha256(raw).hexdigest() == digest
            blobs += 1
    keys = {(f, c, r) for f in truth for c in plan['conditions'] for r in range(plan['repetitions'])}
    records = {(r['family'], r['condition'], r['repetition']): r for r in rows}
    assert len(records) == len(rows) and records.keys() <= keys
    assert Counter(r['status'] for r in rows) == status['counts']
    audit = dict(verified_raw_blobs=blobs, missing_rows=len(keys - records.keys()),
                 identical_input_family_count=0, repeat_science_matches=Counter(),
                 repeat_science_mismatches=Counter())
    for f in truth:
        family_rows = [r for (name, _, _), r in records.items() if name == f]
        assert len({json.dumps(r['input_sha256'], sort_keys=True) for r in family_rows}) <= 1
        assert all(r['true_T2'] == len(truth[f]['T2']) for r in family_rows)
        if len(family_rows) == len(plan['conditions']) * plan['repetitions']:
            audit['identical_input_family_count'] += 1
        for name in ['aioi', 'generax']:
            engine_rows = [r for r in family_rows if r['condition'].startswith(name + '_')]
            assert len({tuple(normalize_command(r)) for r in engine_rows}) <= 1
            for r in engine_rows:
                assert ('--mad-rooting' in r['measurement']['argv']) == r['condition'].endswith('_on')
                first = records.get((f, r['condition'], 0), {})
                if r['repetition'] and 'science' in r and 'science' in first:
                    counter = 'repeat_science_matches' if r['science'] == first['science'] else 'repeat_science_mismatches'
                    audit[counter][r['condition']] += 1
    return manifest, truth, records, audit


def summarize(manifest, truth, records):
    plan = manifest['plan']
    conditions = plan['conditions']
    families = list(truth)
    family_rows = []
    statuses = {c: Counter() for c in conditions}
    for f in families:
        for c in conditions:
            runs = [records.get((f, c, r), {'status': 'missing'}) for r in range(plan['repetitions'])]
            statuses[c].update(r['status'] for r in runs)
            primary = runs[0]
            score = primary.get('science', {})
            samples = [r['measurement'] for r in runs if 'measurement' in r]
            row = dict(family=f, stratum=truth[f]['stratum'], condition=c, primary_status=primary['status'],
                       valid=bool(score), root_correct=int(score.get('root_correct', False)),
                       reconciled_root_correct=int(score.get('reconciled_root_correct', False)),
                       initial_root_correct=score.get('initial_root_correct'),
                       history_root_differs=bool(score and score['inferred_root'] != score['reconciled_root']),
                       TP=score.get('TP', 0), FP=score.get('FP', 0), FN=score.get('FN', len(truth[f]['T2'])),
                       true_T2=len(truth[f]['T2']), measured_repeats=len(samples),
                       wall_seconds=statistics.median(r['wall_seconds'] for r in samples) if len(samples) == plan['repetitions'] else None,
                       cpu_seconds=statistics.median(r['cpu_seconds'] for r in samples) if len(samples) == plan['repetitions'] else None,
                       peak_RSS_bytes=statistics.median(r['peak_RSS_bytes'] for r in samples) if len(samples) == plan['repetitions'] else None)
            family_rows.append(row)
    lookup = {(r['family'], r['condition']): r for r in family_rows}
    rng = np.random.default_rng(plan['statistics']['bootstrap_seed'])
    strata = plan['simulation']['strata']
    indexes = {s: np.array([i for i,f in enumerate(families) if truth[f]['stratum'] == s]) for s in strata}
    samples = {s: rng.choice(ids, (plan['statistics']['bootstrap_draws'], len(ids))) for s, ids in indexes.items()}
    indexes['all'] = np.arange(len(families))
    samples['all'] = np.concatenate([samples[s] for s in strata], axis=1)
    data = np.array([[[lookup[f,c][key] for key in ['root_correct','TP','FP','FN','wall_seconds']]
                      for c in conditions] for f in families], dtype=float)
    plot_values = {}
    groups = {}
    for group in ['all', *strata]:
        ids = indexes[group]
        draws = data[samples[group]]
        roots = draws[..., 0].mean(axis=1)
        f1 = aggregate(draws, family_axis=1)
        group_rows = {c: [lookup[families[i], c] for i in ids] for c in conditions}
        methods = {}
        for j, c in enumerate(conditions):
            rows = group_rows[c]
            tp, fp, fn = [sum(r[k] for r in rows) for k in ['TP','FP','FN']]
            wall = [r['wall_seconds'] for r in rows if r['wall_seconds'] is not None]
            methods[c] = dict(families=len(ids), valid=sum(r['valid'] for r in rows),
                              root_correct=sum(r['root_correct'] for r in rows),
                              root_accuracy=float(data[ids,j,0].mean()), root_CI95=interval(roots[:,j]),
                              reconciled_root_correct=sum(r['reconciled_root_correct'] for r in rows),
                              history_root_differs=sum(r['history_root_differs'] for r in rows),
                              TP=tp, FP=fp, FN=fn, T2_F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,
                              T2_F1_CI95=interval(f1[:,j]),
                              precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None,
                              wall_families=len(wall), wall_median=statistics.median(wall) if wall else None,
                              CPU_median=statistics.median([r['cpu_seconds'] for r in rows if r['cpu_seconds'] is not None]) if wall else None,
                              peak_MiB_median=statistics.median([r['peak_RSS_bytes'] for r in rows if r['peak_RSS_bytes'] is not None])/1024**2 if wall else None)
        deltas = {}
        for name in ['aioi', 'generax']:
            off = conditions.index(name + '_off')
            on = conditions.index(name + '_on')
            ratio = data[ids,on,4] / data[ids,off,4]
            ratio_draws = draws[...,on,4] / draws[...,off,4]
            off_result, on_result = methods[conditions[off]], methods[conditions[on]]
            paired_roots = data[ids,on,0] - data[ids,off,0]
            deltas[name] = dict(root_accuracy_change=on_result['root_accuracy']-off_result['root_accuracy'],
                                root_change_CI95=interval(roots[:,on]-roots[:,off]),
                                roots_gained=int((paired_roots == 1).sum()), roots_lost=int((paired_roots == -1).sum()),
                                T2_F1_change=on_result['T2_F1']-off_result['T2_F1'],
                                T2_F1_change_CI95=interval(f1[:,on]-f1[:,off]),
                                paired_wall_ratio_median=float(np.nanmedian(ratio)) if np.isfinite(ratio).any() else None,
                                paired_wall_ratio_CI95=interval(np.nanmedian(ratio_draws, axis=1)) if np.isfinite(ratio).any() else None)
        common = [i for i in ids if all(lookup[families[i], c]['valid'] for c in conditions)]
        groups[group] = dict(methods=methods, on_minus_off=deltas, common_valid_families=len(common),
                             common_valid={c: dict(root_accuracy=float(data[common,j,0].mean()),
                                 T2_F1=float(aggregate(data[common,j,:])))
                                 for j,c in enumerate(conditions)} if common else {})
        plot_values[group] = [list(roots.T), list(f1.T), [data[ids,j,4][np.isfinite(data[ids,j,4])] for j in range(len(conditions))]]
    return dict(groups=groups, all_run_statuses=statuses), family_rows, plot_values


def draw(dest, values, labels=LABELS, colors=COLORS,
         title='MAD ON/OFF with joint gene-tree and root search'):
    names = ['Correct roots (%) ↑', 'Directed transfer T2 micro F1 ↑', 'Wall time (seconds) ↓']
    for basename, groups in [('mad-comparison', ['all']), ('mad-by-rate', ['clock', 'rate_variable'])]:
        fig, axes = plt.subplots(len(groups), 3, figsize=(11 + max(0, len(labels)-4), 3.55 * len(groups)), squeeze=False)
        limits = []
        for j in range(3):
            whiskers = boxplot_stats([d for group in groups for d in values[group][j] if len(d)], whis=1.5)
            lo = min(s['whislo'] for s in whiskers) if whiskers else 0.
            hi = max(s['whishi'] for s in whiskers) if whiskers else 1.
            margin = max(.01, .08*(hi-lo))
            limits.append((max(0,lo-margin), min(1,hi+margin) if j < 2 else hi+margin))
        for row, group in enumerate(groups):
            for j, ax in enumerate(axes[row]):
                data = values[group][j]
                if not all(len(d) for d in data):
                    ax.text(.5,.5,'Insufficient observations',ha='center',va='center')
                    continue
                parts = ax.boxplot(data, tick_labels=labels, showfliers=False, whis=1.5,
                                   patch_artist=True, medianprops={'color':'#20262d','linewidth':1.4})
                for patch,color in zip(parts['boxes'],colors):
                    patch.set_facecolor(color)
                    patch.set_edgecolor('#465463')
                if len(labels) > 4:
                    ax.tick_params(axis='x', labelsize=9)
                ax.set_ylim(*limits[j])
                ax.set_title(names[j],fontsize=10,loc='left')
                ax.grid(axis='y',alpha=.2)
                ax.set_axisbelow(True)
                if j == 0:
                    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
                    ax.set_ylabel({'all':'All 120 families','clock':'Strict clock · 60 families',
                                   'rate_variable':'Variable rates · 60 families'}[group])
        fig.suptitle(title, fontsize=13, fontweight='bold')
        fig.text(.02, .015, 'Accuracy boxes: 4,000 paired family bootstrap draws. Time boxes: family medians of three runs. Whiskers: 1.5 IQR.', fontsize=8)
        fig.tight_layout(rect=(0,.055,1,.94))
        for fmt in ['png','svg']:
            fig.savefig(dest / f'{basename}.{fmt}', dpi=220, facecolor='white')
        plt.close(fig)


def main(work, dest):
    manifest, truth, records, audit = read(work)
    result, family_rows, values = summarize(manifest, truth, records)
    dest.mkdir(parents=True, exist_ok=True)
    dump(dest/'summary.json', dict(result, integrity=audit))
    dump(dest/'manifest.json', manifest)
    with (dest/'family-scores.csv').open('w', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(family_rows[0]))
        writer.writeheader()
        writer.writerows(family_rows)
    draw(dest, values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    main(args.work, args.output)
