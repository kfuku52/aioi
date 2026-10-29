"""Independent scalar checks of exported denominators, ratios and box values."""
import argparse
from collections import Counter,defaultdict
import csv
import json
import math
from pathlib import Path
import statistics


def read(path):return json.loads(path.read_text())


def rows(path):
    with path.open(newline='') as stream:return list(csv.DictReader(stream))


def close(a,b):
    if a is None or a=='':assert b is None,(a,b)
    else:assert b is not None and math.isclose(float(a),b,abs_tol=1e-12,rel_tol=1e-12),(a,b)


def validate(base):
    out=base/'analysis';parsed=read(base/'parsed.json');summary=read(out/'summary.json');ff=rows(out/'family-metrics.csv');ee=rows(out/'event-metrics.csv');cc=rows(out/'completion.csv')
    first={(r['dataset'],r['method']):r for r in parsed if r['repetition']==0};grouped=defaultdict(list)
    for r in parsed:grouped[r['dataset'],r['method']].append(r)
    assert len(parsed)==len(cc)==4320 and len(ff)==1440
    assert len({(r['dataset'],r['method']) for r in ff})==1440
    assert len({(r['dataset'],r['method'],r['repetition']) for r in cc})==4320
    assert Counter(r['status'] for r in cc)==Counter(r['status'] for r in parsed)
    common=defaultdict(set)
    for r in ff:
        key=r['dataset'],r['method'];source=first[key];rr=grouped[key]
        close(r['wall'],statistics.median(x['wall'] for x in rr) if all(x['wall'] is not None for x in rr) else None)
        assert source['status']==r['status'] and len(rr)==3
        if r['common_accuracy']!='True':continue
        common[r['profile']].add(r['family'])
        close(r['RF'],source['topology']['unrooted_rf_normalized']);close(r['raw_RF'],source['topology']['unrooted_rf'])
        baseline=first[r['dataset'],'aioi_DTL']['duplications'];present={tuple(map(tuple,d['signature'])) for d in source['duplications']}
        confidence=[d['confidence'] for d in baseline];removed=[int(tuple(map(tuple,d['signature'])) not in present) for d in baseline]
        cv=sum((a-statistics.mean(removed))*(statistics.mean(confidence)-b) for a,b in zip(removed,confidence))/len(baseline) if baseline else 0.
        close(r['selectivity'],cv)
    for r in ee:
        source=first[r['dataset'],r['method']]['events'][r['event']]
        for k,v in source.items():close(r[k],float(v) if v is not None else None)
        tp,fp,fn=(int(r[k]) for k in ('TP','FP','FN'))
        assert int(r['true_events'])==tp+fn and int(r['predicted_events'])==tp+fp
        for key,(a,b) in dict(F1=(2*tp,2*tp+fp+fn),recall=(tp,tp+fn),precision=(tp,tp+fp),FDR=(fp,tp+fp),candidate_FPR=(int(r['candidate_FP']),int(r['candidate_negative_sites'])),candidate_accuracy=(int(r['candidate_TP'])+int(r['candidate_TN']),int(r['candidate_sites']))).items():close(r[key],a/b if b else None)
    for profile,ids in common.items():
        assert len(ids)==summary['profiles'][profile]['common_families']
        assert len([r for r in ee if r['profile']==profile])==len(ids)*6*5
        for method,table in summary['profiles'][profile]['methods'].items():
            fr=[r for r in ff if r['profile']==profile and r['method']==method and r['common_accuracy']=='True']
            close(table['RF_mean'],statistics.mean(float(r['RF']) for r in fr))
            close(table['RF_median'],statistics.median(float(r['RF']) for r in fr))
            for kind,event in table['events'].items():
                er=[r for r in ee if r['profile']==profile and r['method']==method and r['event']==kind]
                for key in ('TP','FP','FN','true_events','predicted_events'):
                    assert event[key]==sum(int(r[key]) for r in er)
                tp,fp,fn=(event[k] for k in ('TP','FP','FN'))
                close(event['F1'],2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)
                close(event['count_MAE'],statistics.mean(abs(int(r['predicted_events'])-int(r['true_events'])) for r in er))
                close(event['count_exact_fraction'],statistics.mean(int(r['predicted_events'])==int(r['true_events']) for r in er))
    buckets=defaultdict(list);families={(r['family'],r['profile'],r['method']):r for r in ff}
    for r in rows(out/'boxplot-values.csv'):
        source=families[r['family'],r['profile'],r['method']];metric=r['metric'];value=float(source[metric])*(1000 if metric=='selectivity' else 1)
        close(r['value'],value)
        if metric.endswith(('_F1','_recall')):assert float(source[metric.split('_')[0]+'_true_events'])>0
        if metric.endswith('_precision'):assert source[metric]!=''
        buckets[r['figure'],r['profile'],r['generator'],metric,r['method']].append(value)
    for b in read(out/'box-statistics.json'):
        samples=buckets[b['figure'],b['profile'],b['generator'] or '',b['metric'],b['method']]
        assert len(samples)==b['n']
        if samples:
            qs=statistics.quantiles(samples,n=4,method='inclusive') if len(samples)>1 else samples*3
            for key,value in zip(('q1','median','q3'),qs):close(b[key],value)
            low=qs[0]-1.5*(qs[2]-qs[0]);high=qs[2]+1.5*(qs[2]-qs[0])
            # Matplotlib includes Q1/Q3 when all nonoutlier values lie inward.
            close(b['whislo'],min([x for x in samples if x>=low]+[qs[0]]))
            close(b['whishi'],max([x for x in samples if x<=high]+[qs[2]]))
    axes=read(out/'axis-ranges.json')
    assert all(a['scale']=='linear' and not a['outliers_visible'] and a['points']==0 for a in axes)
    assert all(a['limits'][0]==0 for a in axes if a['metric']=='wall')
    result=dict(status='passed',completion_rows=len(cc),family_rows=len(ff),event_rows=len(ee),event_ratio_checks=len(ee)*6,box_values=sum(map(len,buckets.values())),box_groups=len(read(out/'box-statistics.json')),common_families={k:len(v) for k,v in common.items()},independent_checks='scalar ratios, count identities, family timing medians, scalar DCS covariance, inclusive quartiles and whiskers, truth-positive subsets and actual planned denominators')
    (out/'quantitative-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args();validate(args.directory.resolve())
