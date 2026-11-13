"""Read the sealed independent MAD comparison and evaluate its default gate."""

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
from mad_newton_readout import event_multiset
from mad_rooting_readout import aggregate, boxplot_stats, interval, normalize_command, plt, PercentFormatter
from mad_speed_readout import load, native_file
from mad_newton_independent import METHODS
from common import dump, sha


def audit(work, phase, truth, repetitions, validator):
    path = work/f'{phase}.sqlite3'
    status = json.loads((work/f'{phase}-status.json').read_bytes())
    assert sha(path)==status['sha256']
    data = load(path)
    expected = {(f,m,r) for f in truth for m in METHODS for r in range(repetitions)}
    assert data.keys()<=expected and Counter(r['status'] for r in data.values())==status['statuses']
    blobs = 0
    results = Counter()
    changes = []
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        for packed,size,digest in db.execute('SELECT gzip,size,sha256 FROM files'):
            raw = gzip.decompress(packed)
            assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
            blobs += 1
        for f in truth:
            first = {}
            for r in range(repetitions):
                a,b = [data.get((f,m,r)) for m in METHODS]
                if a and b:
                    assert a['input_sha256']==b['input_sha256']
                    assert [v for v in normalize_command(a) if v!='--mad-branch-brent']==[
                        v for v in normalize_command(b) if v!='--mad-branch-newton']
                    results['matched_input_and_command_pairs'] += 1
                science, trace = {}, {}
                for m in METHODS:
                    row = data.get((f,m,r),{})
                    if 'science' not in row:
                        continue
                    raw = json.loads(native_file(db,f,m,r,'aioi.run.json'))
                    validator.validate(raw)
                    results['validated_schema'] += 1
                    science[m] = scientific_run(raw)
                    trace[m] = native_file(db,f,m,r,'aioi.search.jsonl')
                    if r==0:
                        first[m] = science[m],trace[m]
                    elif first.get(m)==(science[m],trace[m]):
                        results['exact_repeat'] += 1
                if phase=='fallback' and len(science)==2:
                    results['exact_fallback_pairs'] += (a['status']==b['status'] and science['brent']==science['newton']
                        and trace['brent']==trace['newton'] and all(
                            row['counters']['mad_newton_iterations']==0 and row['counters']['mad_brent_interior_trials']>0
                            for row in (a,b)))
                if phase=='primary' and r==0 and len(science)==2:
                    sa,sb = a['science'],b['science']
                    doc_a,doc_b = [science[m]['outputs']['reconciliation_document'] for m in METHODS]
                    results['same_root'] += sa['inferred_root']==sb['inferred_root']
                    results['same_directed_T2'] += sa['events']==sb['events']
                    results['same_representative_R'] += event_multiset(doc_a)==event_multiset(doc_b)
                    results['same_H'] += (next(t for t in doc_a['trees'] if t['id']=='H')
                                          ==next(t for t in doc_b['trees'] if t['id']=='H'))
                    changes.append(dict(family=f,objective=sb['scores']['objective_value']-sa['scores']['objective_value'],
                                        sequence=sb['scores']['log_sequence']-sa['scores']['log_sequence'],
                                        reconciliation=sb['scores']['log_reconciliation']-sa['scores']['log_reconciliation'],
                                        evaluations=sb['total_evaluations']-sa['total_evaluations']))
    return data,dict(counts=results,expected=len(expected),present=len(data),missing=len(expected-data.keys()),
                     verified_blobs=blobs,statuses=status['statuses'],changes=changes)


def family_scores(data, truth, repetitions):
    rows = []
    for f,t in truth.items():
        for method in METHODS:
            runs = [data.get((f,method,i),{'status':'missing'}) for i in range(repetitions)]
            first = runs[0].get('science',{})
            record = {k:t[k] for k in ('size','model','clock','stratum','genes','species')}
            record.update(family=f,method=method,status=runs[0]['status'],
                          root_correct=int(first.get('root_correct',False)),
                          TP=first.get('TP',0),FP=first.get('FP',0),FN=first.get('FN',len(t['T2'])),
                          true_T2=len(t['T2']),evaluations=first.get('total_evaluations'))
            measured = [r['measurement'] for r in runs if 'measurement' in r]
            for metric in ('wall_seconds','cpu_seconds','peak_RSS_bytes'):
                record[metric] = statistics.median(r[metric] for r in measured) if len(measured)==repetitions else None
            rows.append(record)
    return rows


def group(rows, plan):
    by_family = {(r['family'],r['method']):r for r in rows}
    ids = sorted({r['family'] for r in rows})
    strata = {by_family[f,'brent']['stratum'] for f in ids}
    rng = np.random.default_rng(plan['statistics']['bootstrap_seed'])
    draws = []
    for stratum in sorted(strata):
        indexes = [i for i,f in enumerate(ids) if by_family[f,'brent']['stratum']==stratum]
        draws.append(rng.choice(indexes,(plan['statistics']['bootstrap_draws'],len(indexes))))
    data = np.array([[[by_family[f,m][k] for k in ('root_correct','TP','FP','FN','wall_seconds')]
                      for m in METHODS] for f in ids],dtype=float)
    samples = data[np.concatenate(draws,axis=1)]
    roots, f1 = samples[...,0].mean(axis=1), aggregate(samples,family_axis=1)
    wall_ratio = data[:,1,4]/data[:,0,4]
    wall_draws = samples[...,1,4]/samples[...,0,4]
    root_delta, f1_delta = np.diff(data[...,0],axis=1), np.diff(aggregate(data))
    output = dict(families=len(ids),root_change=float(root_delta.mean()),F1_change=float(f1_delta[0]),
                  roots_gained=int((root_delta>0).sum()),roots_lost=int((root_delta<0).sum()),
                  root_change_CI95=interval(roots[:,1]-roots[:,0]),F1_change_CI95=interval(f1[:,1]-f1[:,0]),
                  wall_pairs=int(np.isfinite(wall_ratio).sum()),
                  wall_ratio=float(np.nanmedian(wall_ratio)) if np.isfinite(wall_ratio).any() else None,
                  wall_ratio_CI95=interval(np.nanmedian(wall_draws,axis=1)) if np.isfinite(wall_ratio).any() else None,
                  methods={})
    for j,m in enumerate(METHODS):
        valid = [r for r in rows if r['method']==m]
        medians = {}
        for key in ('wall_seconds','cpu_seconds','peak_RSS_bytes','evaluations'):
            values = [r[key] for r in valid if r[key] is not None]
            medians[key] = statistics.median(values) if values else None
        tp,fp,fn = data[:,j,1:4].sum(axis=0).astype(int).tolist()
        output['methods'][m] = dict(root_correct=int(data[:,j,0].sum()),root_CI95=interval(roots[:,j]),
                                    T2_F1=float(aggregate(data)[j]),T2_F1_CI95=interval(f1[:,j]),
                                    TP=tp,FP=fp,FN=fn,primary_statuses=Counter(r['status'] for r in valid),medians=medians)
    values = [list(roots.T),list(f1.T),[x[np.isfinite(x)] for x in data[:,:,4].T]]
    return output,values


def plot(path, panels):
    fig,axes = plt.subplots(len(panels),3,figsize=(10,3.05*len(panels)+.45),squeeze=False)
    for row, (label,values) in enumerate(panels):
        for col,(metric,box) in enumerate(zip(('Correct roots (%) ↑','Directed transfer micro F1 ↑','Wall time (seconds) ↓'),values)):
            ax = axes[row,col]
            if not all(len(x) for x in box):
                ax.text(.5,.5,'Insufficient observations',ha='center',va='center')
                continue
            stats = boxplot_stats(box,whis=1.5)
            drawn = ax.bxp(stats,showfliers=False,patch_artist=True,medianprops={'color':'#23313c'})
            for patch,color in zip(drawn['boxes'],('#a8b8ca','#237a87')):
                patch.set_facecolor(color)
            low,high = min(s['whislo'] for s in stats),max(s['whishi'] for s in stats)
            margin = max(.01,.08*(high-low))
            ax.set_ylim(max(0,low-margin),min(1,high+margin) if col<2 else high+margin)
            ax.set_xticks([1,2],['Brent','Newton'])
            ax.set_title(metric,fontsize=10,loc='left')
            ax.grid(axis='y',alpha=.2)
            ax.set_axisbelow(True)
            if col==0:
                ax.yaxis.set_major_formatter(PercentFormatter(xmax=1,decimals=0))
                ax.set_ylabel(label)
    fig.suptitle('MAD rooting on independent DTL families',fontweight='bold')
    fig.text(.02,.014,'Accuracy: 4,000 paired family bootstrap draws. Time: per-family median of two runs. Whiskers: 1.5 IQR.',fontsize=8)
    fig.tight_layout(rect=(0,.05,1,.94))
    for ext in ('png','svg'):
        fig.savefig(path.with_suffix('.'+ext),dpi=220,facecolor='white')
    plt.close(fig)


def report(work, output):
    manifest = json.loads((work/'manifest.json').read_bytes())
    plan = manifest['plan']
    assert sha(work/'cohort.sqlite3')==manifest['cohort_sha256']
    assert all(sha(p)==h for p,h in manifest['sources'].items())
    schema = Path(__file__).resolve().parents[2]/'schemas/run.schema.json'
    validator = Draft202012Validator(json.loads(schema.read_bytes()))
    output.mkdir(parents=True,exist_ok=True)
    audits = {}
    with sqlite3.connect(work/'cohort.sqlite3') as db:
        for phase in ('pilot','primary','fallback'):
            truth = {f:json.loads(t) for f,t in db.execute('SELECT id,truth_json FROM families WHERE phase=? ORDER BY id',(phase,))}
            reps = plan[phase]['repetitions']
            data,audits[phase] = audit(work,phase,truth,reps,validator)
            if phase=='primary':
                rows = family_scores(data,truth,reps)
            if phase=='fallback':
                fallback_expected = len(truth)
    assert len(rows)==2*len(plan['primary']['bins'])*len(plan['primary']['models'])*plan['primary']['families_per_cell']
    groups, values = {}, {}
    names = [('all',rows)]
    sizes = [b['id'] for b in plan['primary']['bins']]
    models = plan['primary']['models']
    names.extend((k,[r for r in rows if r[field]==k]) for field,options in (('size',sizes),('model',models)) for k in options)
    names.extend((f'{s}:{m}',[r for r in rows if r['size']==s and r['model']==m]) for s in sizes for m in models)
    for name,records in names:
        groups[name],values[name] = group(records,plan)
    overall = groups['all']
    thresholds = plan['gate']
    quality = (overall['root_change']>=0 and overall['F1_change']>=0 and
               all(overall[k][0]>-thresholds['max_pooled_lower_bound_loss'] for k in ('root_change_CI95','F1_change_CI95')))
    strata = [groups[k] for k in sizes+models]
    checks = dict(primary_complete=audits['primary']['statuses']=={'success':audits['primary']['expected']} and not audits['primary']['missing'],
                  pooled_quality=quality,
                  size_model_quality=all(g[k]>=-thresholds['max_size_or_model_point_loss'] for g in strata for k in ('root_change','F1_change')),
                  pooled_wall=overall['wall_pairs']==overall['families'] and overall['wall_ratio_CI95'][1]<thresholds['max_pooled_upper_wall_ratio'],
                  size_model_wall=all(g['wall_ratio'] is not None and g['wall_ratio']<=thresholds['max_size_or_model_median_wall_ratio'] for g in strata),
                  fallback=audits['fallback']['counts']['exact_fallback_pairs']==fallback_expected and not audits['fallback']['missing'])
    dump(output/'summary.json',dict(groups=groups,audits=audits,gate=checks | {'passed':all(checks.values())}))
    dump(output/'manifest.json',manifest | {'results':{p:sha(work/f'{p}.sqlite3') for p in audits}})
    with (output/'family-scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot(output/'overall',[(f"All {overall['families']} families",values['all'])])
    plot(output/'by-size',[(f"{b['genes'][0]}–{b['genes'][1]} tips",values[b['id']]) for b in plan['primary']['bins']])
    plot(output/'by-model',[(m,values[m]) for m in models])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    report(args.work,args.output)
