"""Post-measurement paired parameter/resource accuracy, no product tuning."""
import collections, math, random, statistics, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from fair_compare import read,dump,sha
base=ROOT/'benchmarks/results/ml-gradient-heldout';rows=read(base/'paired-results.json');data={d['id']:d for d in read(base/'five-datasets.json')}
groups=collections.defaultdict(dict)
for r in rows:groups[r['dataset']][r['method']]=r
rf=collections.Counter();joint=[];counts=[];times=collections.defaultdict(lambda:collections.defaultdict(list))
rates=collections.defaultdict(lambda:collections.defaultdict(lambda:collections.defaultdict(list)))
diag_max=0
for key,p in groups.items():
    a,x=p['fast'],p['analytic'];delta=x['metrics']['unrooted_rf_normalized']-a['metrics']['unrooted_rf_normalized']
    rf['better' if delta<0 else 'worse' if delta>0 else 'equal']+=1;joint.append(x['objective']-a['objective']);counts.append((x['total_counted'],a['total_counted']))
    for m in ['fast','analytic']:times[m][a['family']].append(math.log(p[m]['wall_seconds']/p['baseline']['wall_seconds']))
    values={m:read(Path(p[m]['folder'])/'aioi.run.json') for m in p}
    old,new=values['baseline']['parameter_diagnostics'],values['fast']['parameter_diagnostics']
    for s,t in zip(old['conditional_slices'],new['conditional_slices']):
        for k in s:
            if isinstance(s[k],float) and isinstance(t.get(k),float):diag_max=max(diag_max,abs(s[k]-t[k]))
    meta=read(Path(data[key]['directory'])/'history.json')
    if 'generating_rates' in meta:
        for m,v in values.items():
            for name,truth in zip(['duplication','transfer','loss'],meta['generating_rates']):rates[m][name][a['family']].append(abs(v['model']['dtl_parameters'][name]-truth))
ratio={}
for m,families in times.items():
    v=[statistics.mean(x) for x in families.values()];rng=random.Random(2026122402)
    boot=sorted(math.exp(statistics.mean(rng.choices(v,k=len(v)))) for _ in range(5000))
    ratio[m]=dict(geometric_mean=math.exp(statistics.mean(v)),exploratory_ci95=[boot[124],boot[4874]],families=len(v))
result=dict(analytic_RF_pairs=dict(rf),analytic_joint_difference=[min(joint),max(joint)],
    analytic_actual_counts_equal=sum(a==b for a,b in counts),analytic_mean_trials=statistics.mean(a for a,b in counts),legacy_mean_trials=statistics.mean(b for a,b in counts),
    paired_family_time_ratios=ratio,maximum_common_default_diagnostic_scalar_difference=diag_max,
    known_native_rate_MAE={m:{k:dict(mean=statistics.mean(statistics.mean(v) for v in families.values()),families=len(families)) for k,families in axes.items()} for m,axes in rates.items()},
    scope='16 known native-propensity families; no generating rates for MSC or synthetic large cases; cross-tool rates not compared;112 paired inputs/20 families, one timing repetition; no heldout tuning',
    source_sha256=sha(Path(__file__)))
dump(ROOT/'docs/validation/ml-gradient-parameter-metrics.json',result);print(result,flush=True)
