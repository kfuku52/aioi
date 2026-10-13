"""Metadata-selected post-study profiling; excluded from accuracy time budgets."""
import json, statistics, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from rate_reuse_study import command, execute, frozen, read, dump, scientific_diagnostics
base=Path(sys.argv[1]).resolve();cfg=frozen(base)['design'];label=sys.argv[2] if len(sys.argv)>2 else 'profiles-serial'
assert label in ['profiles','profiles-serial']
selected=[d for d in read(base/'datasets.json') if d['family'] in ['pure-00','pure-01','dtlx-00','dtlx-01','msc-00','msc-01'] and d['eta_true'] in [.3,None] and d['sites']==500]
assert len(selected)==6
rows=[]
for d in selected:
    for method in ['baseline','reuse']:
        folder=base/label/d['id']/method
        if (folder/'result.json').exists():r=read(folder/'result.json')
        else:
            r=execute(command(d,method,cfg['equal_total_evaluations'],folder,True),folder,time.perf_counter()+60);dump(folder/'result.json',r)
        assert r['exit_code'] in [0,6]
        actual=read(folder/'aioi.run.json');original=read(base/'equal-work'/d['id']/method/'aioi.run.json')
        for key in ['model','scores','search','outputs']:assert actual[key]==original[key],(d['id'],method,key)
        assert scientific_diagnostics(actual['parameter_diagnostics'])==scientific_diagnostics(original['parameter_diagnostics'])
        assert (folder/'aioi.search.jsonl').read_bytes()==(base/'equal-work'/d['id']/method/'aioi.search.jsonl').read_bytes()
        profile=read(folder/'timing.json');ph=profile['phases'];total=ph['run']['inclusive_seconds']
        assert abs(sum(v['exclusive_seconds'] for v in ph.values())-total)<1e-8
        rows.append(dict(dataset=d['id'],method=method,profile_seconds=total,phases=ph,counters=profile['counters']))
pairs=[]
for d in selected:
    a,b=[next(r for r in rows if r['dataset']==d['id'] and r['method']==m) for m in ['baseline','reuse']]
    ratio={k:b['phases'][k]['inclusive_seconds']/a['phases'][k]['inclusive_seconds'] for k in ['dtl_parameter_fit','dtl_backend','dtl_certificate','extinction_observed','extinction_biological','reconciliation_evaluate','run']}
    pairs.append(dict(dataset=d['id'],ratios=ratio,baseline_counters=a['counters'],reuse_counters=b['counters']))
result=dict(metadata_selection='First two pure/DTLX/MSC families; generating eta.3 or unknown;500sites. Chosen without outcomes; post-hoc verification/profiling cost excluded from primary budgets.',measurement=label,
            runs=len(rows),states_equal_to_unprofiled=True,median_ratios={k:statistics.median(v['ratios'][k] for v in pairs) for k in pairs[0]['ratios']},pairs=pairs,rows=rows)
dump(base/('profile-analysis-serial.json' if label=='profiles-serial' else 'profile-analysis.json'),result);print(json.dumps({k:v for k,v in result.items() if k not in ['rows','pairs']},indent=2))
