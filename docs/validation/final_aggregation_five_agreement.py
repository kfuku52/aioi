"""Audit new five-method scientific results against the frozen previous report."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from final_aggregation_study import read,dump,sha
from final_aggregation_agreement import agreement
old=read(ROOT/'benchmarks/results/fair-solver-layout/results.json');new=read(ROOT/'benchmarks/results/fair-final-aggregation/results.json')
key=lambda r:(r['dataset'],r['method'],r['repetition'])
prior={key(r):r for r in old};assert len(prior)==len(old)==len(new)==560
counts=dict(unchanged_GeneRax_keys=0,native_inference_agreement_pairs=0,native_exact_tree_trace_pairs=0)
resource_differences=[];score_differences=[]
for r in new:
    a=prior[key(r)];assert r['status']==a['status']=='success'
    assert r['metrics']==a['metrics'] and r['eta']==a['eta'] and r['eta_absolute_error']==a['eta_absolute_error']
    if r['method'].startswith('GeneRax'):
        assert r['key']==a['key'] and r['reused'] and r['wall_seconds']==a['wall_seconds'];counts['unchanged_GeneRax_keys']+=1
    else:
        da,db=Path(a['folder']),Path(r['folder']);va,vb=read(da/'aioi.run.json'),read(db/'aioi.run.json')
        score_differences.append(agreement(va,vb));counts['native_inference_agreement_pairs']+=1
        for suffix in ['gene_tree.nwk','search.jsonl']:assert (da/('aioi.'+suffix)).read_bytes()==(db/('aioi.'+suffix)).read_bytes()
        counts['native_exact_tree_trace_pairs']+=1
        resource_differences.append(dict(dataset=r['dataset'],method=r['method'],old=va['parameter_diagnostics']['DTL_rate_cache_peak_accounted_bytes'],new=vb['parameter_diagnostics']['DTL_rate_cache_peak_accounted_bytes']))
dump(ROOT/'docs/validation/final-aggregation-five-agreement.json',dict(status='verified',helper_sha256=sha(Path(__file__)),checks=counts,excluded_resource_fields=['parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes'],maximum_score_difference=max(score_differences),resources=resource_differences))
print(json.dumps(dict(status='verified',checks=counts)))
