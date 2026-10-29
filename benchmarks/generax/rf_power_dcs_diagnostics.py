"""Decompose the existing relative DCS-removal metric without new inference."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[2]
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX')


def read(path):return json.loads(path.read_text())


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def signature(node):return tuple(tuple(c) for c in node['signature'])


def mean(values):return statistics.fmean(values) if values else None


def diagnose(parsed_path,source,output):
    expected=read(source/'analysis-provenance.json')['parsed_sha256']
    assert sha(parsed_path)==expected
    parsed=read(parsed_path);first={(r['dataset'],r['method']):r for r in parsed if r['repetition']==0}
    assert len(first)==1440 and all(r['status']=='success' for r in first.values())
    with (source/'family-metrics.csv').open(newline='') as stream:
        old={(r['dataset'],r['method']):r for r in csv.DictReader(stream)}
    output.mkdir(parents=True,exist_ok=True);families=[];report={}
    for profile in ('challenging','moderate'):
        ids=sorted(d for (d,m),r in first.items() if m=='aioi_DTL' and r['profile']==profile)
        baseline=[n for d in ids for n in first[d,'aioi_DTL']['duplications']]
        with_D=sum(bool(first[d,'aioi_DTL']['duplications']) for d in ids)
        variable=sum(len({n['confidence'] for n in first[d,'aioi_DTL']['duplications']})>1 for d in ids)
        low=[n for n in baseline if n['confidence']<.5]
        part=dict(families=len(ids),baseline_D_nodes=len(baseline),baseline_TP=sum(n['correct'] for n in baseline),
            baseline_FP=sum(not n['correct'] for n in baseline),families_without_D=len(ids)-with_D,
            families_with_D_but_constant_DCS=with_D-variable,variable_DCS_families=variable,
            baseline_zero_DCS=sum(n['confidence']==0 for n in baseline),baseline_DCS_one=sum(n['confidence']==1 for n in baseline),
            descriptive_DCS_below_half=dict(nodes=len(low),true_D=sum(n['correct'] for n in low),false_D=sum(not n['correct'] for n in low)),methods={})
        for method in METHODS:
            counts=Counter();categories=Counter();scores=[];conditional=[];gaps=[];removed_c=[];kept_c=[];eta=[];eta0_scores=[]
            for d in ids:
                base=first[d,'aioi_DTL']['duplications'];candidate=first[d,method];new=candidate['duplications']
                assert len({signature(n) for n in base})==len(base) and len({signature(n) for n in new})==len(new)
                present={signature(n) for n in new};before={signature(n) for n in base}
                removed=[n for n in base if signature(n) not in present];kept=[n for n in base if signature(n) in present]
                added=[n for n in new if signature(n) not in before]
                cc=[n['confidence'] for n in base];rr=[int(signature(n) not in present) for n in base]
                score=statistics.fmean((r-statistics.fmean(rr))*(statistics.fmean(cc)-c) for r,c in zip(rr,cc)) if base else 0.
                if abs(score)<1e-15:score=0.
                assert abs(score-float(old[d,method]['selectivity']))<1e-12
                p=len(removed)/len(base) if base else 0.
                gap=mean([n['confidence'] for n in kept])-mean([n['confidence'] for n in removed]) if removed and kept else None
                factor=p*(1-p)*gap if gap is not None else 0.
                assert abs(score-factor)<1e-12
                category=('no_D' if not base else 'constant_DCS' if len(set(cc))==1 else
                    'none_removed' if not removed else 'all_removed' if not kept else
                    'balanced_partial' if score==0 else 'positive_partial' if score>0 else 'negative_partial')
                categories[category]+=1;scores.append(score)
                if score:conditional.append(score)
                if gap is not None:gaps.append(gap)
                removed_c.extend(n['confidence'] for n in removed);kept_c.extend(n['confidence'] for n in kept)
                counts.update(removed_nodes=len(removed),removed_baseline_TP=sum(n['correct'] for n in removed),
                    removed_baseline_FP=sum(not n['correct'] for n in removed),kept_nodes=len(kept),
                    added_partitions=len(added),added_partition_TP=sum(n['correct'] for n in added),
                    added_partition_FP=sum(not n['correct'] for n in added),predicted_D=len(new),
                    families_with_removal=int(bool(removed)),families_with_partial_removal=int(bool(removed and kept)),
                    families_with_X=int(candidate['events']['X']['predicted_events']>0),
                    X_events=candidate['events']['X']['predicted_events'],T_events=candidate['events']['T']['predicted_events'],
                    D_TP=candidate['events']['D']['TP'],D_FP=candidate['events']['D']['FP'],D_FN=candidate['events']['D']['FN'],
                    own_zero_DCS=sum(n['confidence']==0 for n in new),own_DCS_below_half=sum(n['confidence']<.5 for n in new))
                assert len(new)==len(base)-len(removed)+len(added)
                if candidate.get('eta') is not None:
                    eta.append(candidate['eta'])
                    if candidate['eta']==0:eta0_scores.append(score)
                families.append(dict(dataset=d,family=candidate['family'],profile=profile,method=method,generator=candidate['generator'],regime=candidate['regime'],
                    baseline_nodes=len(base),removed=len(removed),kept=len(kept),added=len(added),removal_fraction=p,
                    mean_removed_DCS=mean([n['confidence'] for n in removed]),mean_kept_DCS=mean([n['confidence'] for n in kept]),
                    DCS_gap=gap,selectivity=score,category=category,eta=candidate.get('eta')))
            assert len(scores)==120 and sum(categories.values())==120
            n_nonzero=len(conditional);mu=mean(conditional)
            assert abs(statistics.fmean(scores)-(n_nonzero/120*mu if mu is not None else 0))<1e-12
            part['methods'][method]=dict(**counts,categories=dict(categories),mean_selectivity=statistics.fmean(scores),
                nonzero_families=n_nonzero,mean_nonzero_selectivity=mu,
                pooled_mean_removed_DCS=mean(removed_c),pooled_mean_kept_DCS=mean(kept_c),
                mean_DCS_gap_with_both_groups=mean(gaps),eta_zero_families=sum(e==0 for e in eta),
                eta_zero_score_contribution=sum(eta0_scores)/120,eta_positive_score_contribution=(sum(scores)-sum(eta0_scores))/120,
                removal_TP_fraction=counts['removed_baseline_TP']/counts['removed_nodes'] if counts['removed_nodes'] else None,
                baseline_false_D_removal_rate=counts['removed_baseline_FP']/part['baseline_FP'],
                baseline_true_D_retention=1-counts['removed_baseline_TP']/part['baseline_TP'],
                full_D_recall=counts['D_TP']/(counts['D_TP']+counts['D_FN']))
        a,b=(part['methods'][m] for m in ('aioi_DLX','aioi_DTLX'))
        qa,qb=(x['nonzero_families']/120 for x in (a,b));ma,mb=(x['mean_nonzero_selectivity'] for x in (a,b))
        delta=a['mean_selectivity']-b['mean_selectivity'];frequency=(qa-qb)*(ma+mb)/2;magnitude=(ma-mb)*(qa+qb)/2
        assert abs(delta-frequency-magnitude)<1e-12
        part['DLX_minus_DTLX_accounting_decomposition']=dict(delta=delta,frequency_component=frequency,
            conditional_magnitude_component=magnitude,frequency_share=frequency/delta,
            interpretation='Symmetric arithmetic decomposition; not a causal effect')
        report[profile]=part
    summary=dict(status='passed',definition='Mean across120 families of Cov(removed baseline D partition, -DCS); reference=aioi DTL',
        DCS='Jaccard overlap of observed species in the two gene child clades; not a posterior probability',
        identity='Presence of gene child partition among candidate duplications; species-branch movement alone is not removal',
        scalar_factorization='p*(1-p)*(mean kept DCS - mean removed DCS)',
        baseline_DTL_zero_by_construction=True,exploratory_posthoc=True,inference_rerun=False,profiles=report,
        source_sha256=dict(parsed=expected,family_metrics=sha(source/'family-metrics.csv'),script=sha(Path(__file__))))
    (output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    with (output/'family-decomposition.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(families[0]));writer.writeheader();writer.writerows(families)
    print(json.dumps({k:dict(variable_DCS=v['variable_DCS_families'],DTLX_nonzero=v['methods']['aioi_DTLX']['nonzero_families'],
        DLX_nonzero=v['methods']['aioi_DLX']['nonzero_families'],frequency_share=v['DLX_minus_DTLX_accounting_decomposition']['frequency_share']) for k,v in report.items()}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parsed',type=Path,default=ROOT/'benchmarks/results/rf-power-20261027-v1/shirokane/parsed.json')
    parser.add_argument('--directory',type=Path,default=ROOT/'docs/validation/rf-power-20261027-v1')
    args=parser.parse_args();diagnose(args.parsed.resolve(),args.directory.resolve(),args.directory.resolve()/'dcs-diagnostics')
