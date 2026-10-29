"""Independently check exported event ratios, family grain and box quartiles."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

from latest_six_refresh import METHODS


def read(path):
    return json.loads(path.read_text())


def csv_rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def close(a,b):
    if a is None or b is None:
        assert a is None and b is None,(a,b)
    else:
        assert math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-12),(a,b)


def validate(base,output):
    root=Path(__file__).resolve().parents[2]
    parsed=read(base/'parsed.json');protocol=read(base/'protocol.json')
    groups=defaultdict(list)
    for r in parsed:groups[r['dataset'],r['method']].append(r)
    assert len(parsed)==864 and all(r['status']=='success' for r in parsed)
    first={k:min(v,key=lambda r:r['repetition']) for k,v in groups.items()}
    families=csv_rows(output/'family-metrics.csv');events=csv_rows(output/'event-metrics.csv')
    assert len(families)==48*6 and len(events)==48*6*5
    for row in events:
        source=first[row['dataset'],row['method']]['events'][row['event']]
        for key in ('TP','FP','FN','true_events','predicted_events','candidate_sites','candidate_negative_sites','candidate_TN','candidate_TP','candidate_FP','FP_outside_candidates'):
            assert int(row[key])==source[key]
        tp,fp,fn=(int(row[k]) for k in ('TP','FP','FN'))
        assert int(row['true_events'])==tp+fn and int(row['predicted_events'])==tp+fp
        ratios={'F1':(2*tp,2*tp+fp+fn),'precision':(tp,tp+fp),'recall':(tp,tp+fn),
            'FDR':(fp,tp+fp),'event_jaccard':(tp,tp+fp+fn),
            'candidate_FPR':(int(row['candidate_FP']),int(row['candidate_negative_sites'])),
            'candidate_accuracy':(int(row['candidate_TP'])+int(row['candidate_TN']),int(row['candidate_sites']))}
        for key,(num,den) in ratios.items():
            close(float(row[key]) if row[key] else None,num/den if den else None)
    by_family={}
    for row in families:
        key=row['dataset'],row['method'];by_family[key]=row
        close(row['wall'],statistics.median(r['wall'] for r in groups[key]))
        assert len(groups[key])==3 and row['repetitions']=='3'
        baseline=first[row['dataset'],'aioi_DTL']['duplications']
        present={tuple(tuple(c) for c in d['signature']) for d in first[key]['duplications']}
        removed=[int(tuple(tuple(c) for c in d['signature']) not in present) for d in baseline]
        confidence=[d['confidence'] for d in baseline]
        if baseline:
            mean_r=sum(removed)/len(removed);mean_c=sum(confidence)/len(confidence)
            covariance=sum((r-mean_r)*(mean_c-c) for r,c in zip(removed,confidence))/len(baseline)
        else:covariance=0.
        close(row['selectivity'],covariance)
        for kind in ('D','T2','X'):
            close(float(row[kind+'_recall']) if row[kind+'_recall'] else None,first[key]['events'][kind]['recall'])
    values=csv_rows(output/'boxplot-values.csv');buckets=defaultdict(list)
    for row in values:
        key=row['family'],row['method'];metric=row['metric'];v=float(row['value'])
        if row['figure']=='event-detail':
            kind,field=metric.split('_',1);close(v,first[key]['events'][kind][field])
            if field in ('F1','recall'):assert first[key]['events'][kind]['true_events']>0
        else:
            close(v,float(by_family[key][metric])*(1000 if metric=='selectivity' else 1))
            if metric in ('T2_F1','D_recall','X_recall'):
                kind=metric.split('_')[0];assert first[key]['events'][kind]['true_events']>0
        buckets[row['figure'],metric,row['method']].append(v)
    stats=read(output/'box-statistics.json')
    assert len(stats)==168
    for row in stats:
        samples=buckets[row['figure'],row['metric'],row['method']]
        assert row['n']==len(samples)
        if samples:
            q=statistics.quantiles(samples,n=4,method='inclusive') if len(samples)>1 else samples*3
            for k,v in zip(('q1','median','q3'),q):close(row[k],v)
        else:assert all(row[k] is None for k in ('q1','median','q3'))
    links=0
    for name in ('dtlx_event_stability_20261027.md','dtlx_event_stability_20261027_historical.md'):
        p=root/'docs'/name
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            target=url.strip('<>').split('#')[0]
            if target and not re.match(r'[a-zA-Z]+://',target):
                assert (p.parent/target).exists(),(name,target);links+=1
    for name,h in protocol['source_sha256'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name
    result=dict(status='passed',families=len({r['family'] for r in families}),family_method_rows=len(families),event_rows=len(events),event_ratio_checks=len(events)*7,
        box_quartiles=len(stats)*3,boxplot_source_values=len(values),local_report_links=links,native_source_hashes=len(protocol['source_sha256']),
        checks='CSV counts from parsed records, independent scalar ratios/covariance, family timing medians, inclusive quartiles and truth-positive subsets; no missing ratio replaced with zero.')
    (output/'quantitative-validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();validate(args.directory.resolve(),args.output.resolve())
