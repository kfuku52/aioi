"""Post-report verification of exact states, diagnostic exception and table cells."""
import collections, json, math, statistics, subprocess, sys
from pathlib import Path
import jsonschema
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from fair_compare import read,dump,sha
from full_ml_study import frozen
from final_aggregation_agreement import state,numeric_agreement
BASE=ROOT/'benchmarks/results/full-ml-heldout';V=ROOT/'docs/validation';checks=collections.Counter()
frozen(BASE)
for name,h in read(V/'full-ml-delivery-preservation.json').items():
    assert sha(ROOT/name)==h,name;checks['supplemental_and_five_preserved_files']+=1
for name,h in read(BASE/'inventory.json').items():
    assert sha(BASE/name)==h;checks['primary_preserved_files']+=1
amend=read(V/'full-ml-analysis-amendment.json')
assert amend['amendment_source_sha256']==sha(V/'full_ml_analysis_amendment.py')
assert amend['failed_primary_log_sha256']==sha(V/'full-ml-primary-analysis-bit-assertion.log')
assert not amend['native_changes'] and not amend['native_tolerance_change']
assert amend['diagnostic_bit_requirement_relaxed_to_existing_final_score_tolerance']
paired=read(BASE/'paired-results.json');large=read(BASE/'large-results.json');groups=collections.defaultdict(dict)
for r in paired+large:
    if r['returned_verified']:groups[(r.get('panel'),r['dataset'])][r['method']]=r
maximum_diagnostic=0
for key,pair in groups.items():
    a,b=[read(Path(pair[m]['folder'])/'aioi.run.json') for m in ['baseline','fast']]
    x,y=state(a),state(b)
    for dx,dy in [(x['parameter_diagnostics'],y['parameter_diagnostics'])]:
        if dx is None:assert dy is None;continue
        assert len(dx['conditional_slices'])==len(dy['conditional_slices'])
        for sx,sy in zip(dx['conditional_slices'],dy['conditional_slices']):
            assert len(sx['points'])==len(sy['points'])
            for px,py in zip(sx['points'],sy['points']):
                assert ('log_reconciliation' in px)==('log_reconciliation' in py)
                vx,vy=px.pop('log_reconciliation',None),py.pop('log_reconciliation',None)
                if vx is None:assert vy is None
                else:
                    assert math.isfinite(vx) and math.isfinite(vy) and abs(vx-vy)<=1e-7
                    maximum_diagnostic=max(maximum_diagnostic,abs(vx-vy))
    assert x==y and a['scores']==b['scores']
    for suffix in ['gene_tree.nwk']:
        assert (Path(pair['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(pair['fast']['folder'])/('aioi.'+suffix)).read_bytes()
    checks['exact_fits_search_tree_and_final_scores_with_declared_diagnostic_exception']+=1
assert maximum_diagnostic==read(V/'full-ml-diagnostic-agreement.json')['maximum_absolute_diagnostic_likelihood_difference']

def cells(file,label):
    line=next(line for line in file.read_text().splitlines() if line.startswith('| '+label+' |'))
    return [x.strip() for x in line.strip('|').split('|')]

analysis=read(BASE/'analysis.json');report=ROOT/'docs/full_ml_scaling.md'
for label,field in [('normalized unrooted RF','RF'),('η MAE','eta_MAE'),('wall秒','seconds'),('peak RSS MiB','rss_MiB')]:
    c=cells(report,label)
    for m,col in [('baseline',1),('fast',2)]:
        assert c[col]==f"{analysis['paired'][m]['family_weighted'][field]['mean']:.6f}"
        checks['paired_report_table_cells']+=1
rates=read(V/'full-ml-parameter-accuracy.json')['results']
for label,field in [('duplication MAE','duplication'),('transfer MAE','transfer'),('loss MAE','loss')]:
    c=cells(report,label)
    for m,col in [('baseline',1),('fast',2)]:
        assert c[col]==f"{rates[m]['MAE'][field]:.6f}";checks['rate_report_table_cells']+=1
for label,panel in [('total60000上限・auto全ML途中','equal-work'),('total5000000上限・全ML／60秒','full-ML')]:
    c=cells(report,label)
    for m,count_col,sec_col,rss_col in [('baseline',1,3,5),('fast',2,4,6)]:
        r=analysis['large'][panel][m]
        assert c[count_col]==f"{r['returned']}/3・{r['converged']}/3"
        assert c[sec_col]==f"{statistics.mean(r['seconds']):.6f}" and c[rss_col]==f"{statistics.mean(r['rss_MiB']):.6f}"
        checks['large_report_table_cells']+=3
supp=ROOT/'benchmarks/results/full-ml-root-agreement';schema=read(ROOT/'schemas/run.schema.json')
for name,h in read(supp/'inventory.json').items():assert sha(supp/name)==h
rootrows=read(supp/'results.json');assert len(rootrows)==6
for r in rootrows:
    assert r['returned_verified'] and r['status']=='partial'
    v=read(Path(r['folder'])/'aioi.run.json');jsonschema.validate(v,schema)
    assert v['search']['root_candidates']==1997 and v['search']['evaluations']==1998
    assert v['search']['final_verification_evaluations']==1 and v['search']['branch_updates']==0
    checks['supplemental_large_root_schema_counts']+=1
c=cells(report,'固定率η=.3・1997根補助比較')
for m,sec_col,rss_col in [('baseline',3,5),('fast',4,6)]:
    selected=[r for r in rootrows if r['method']==m]
    assert c[sec_col]==f"{statistics.mean(r['wall_seconds'] for r in selected):.6f}"
    assert c[rss_col]==f"{statistics.mean(r['process_peak_rss_bytes']/2**20 for r in selected):.6f}"
    checks['root_report_table_cells']+=2
five=ROOT/'docs/five_method_comparison.md';raw=read(ROOT/'benchmarks/results/fair-full-ml-fresh/results.json')
summary=read(ROOT/'benchmarks/results/fair-full-ml-fresh/summary.json')
for m in summary['methods']:
    c=cells(five,m['method']);assert c[1]=='336 / 0 / 0' and c[2]=='0 (0)'
    assert c[3]==f"{m['unrooted_rf_normalized']:.4f}" and c[4]==f"{m['quartet_error']:.4f}"
    assert c[5]==f"{m['wall_seconds']:.4f}" and c[6]==f"{m['process_peak_rss_bytes']/2**20:.4f}"
    assert c[7]==('—' if m['eta_absolute_error'] is None else f"{m['eta_absolute_error']:.4f}")
    status=cells(five,m['method']+' status');assert status[1:]==['336','0','0','0','0','0','0','0']
    assert collections.Counter(r['status'] for r in raw if r['method']==m['method'])=={'success':336}
    checks['five_method_report_rows_and_all_statuses']+=1
assert (V/'full-ml-prior-five-method-comparison.md').read_bytes()==subprocess.check_output(
    ['git','show','3939dc0:docs/five_method_comparison.md'],cwd=ROOT)
checks['prior_five_method_table_matches_baseline_commit']=1
dump(V/'full-ml-delivery-verification.json',dict(status='passed',checks=dict(checks),maximum_diagnostic_difference=maximum_diagnostic))
print(dict(checks))
