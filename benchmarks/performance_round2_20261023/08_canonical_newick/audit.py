#!/usr/bin/env python3
"""Summarize all retained cells without excluding regressions or failures."""
from pathlib import Path
import hashlib,json,os,statistics
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
root=Path(__file__).resolve().parents[3]
out=root/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
result={'series':{}}
for name in ['initial','confirmation','duration-confirmation']:
    path=out/name/'summary.json'
    if not path.exists():result['series'][name]={'status':'unrun'};continue
    rows=json.loads(path.read_text())
    successful=[row for row in rows if row['status']=='success']
    regressions=[{'key':row['key'],'median_paired_ratio':row['median_paired_ratio']} for row in successful if row['median_paired_ratio']>1.03]
    categories={}
    for group,predicate in [('canonical_no_lengths',lambda x:x['cell']['mode']=='canonical' and not x['cell']['lengths']),
                            ('canonical_with_lengths',lambda x:x['cell']['mode']=='canonical' and bool(x['cell']['lengths'])),
                            ('candidate_generation_plus_serialization',lambda x:x['cell']['mode']!='canonical')]:
        selected=[row for row in successful if predicate(row)]
        categories[group]={'completed_cells':len(selected),'median_ratio_range':[min(row['median_paired_ratio'] for row in selected),max(row['median_paired_ratio'] for row in selected)] if selected else None}
    cell=next((row for row in rows if row['key']=='nni-balanced-10-l0-d0'),None)
    samples=json.loads((out/name/'raw.json').read_text())
    small=[{'version':row['version'],'rep':row['rep'],'kernel_wall_seconds':row.get('metrics',{}).get('kernel_wall_seconds'),'kernel_cpu_seconds':row.get('metrics',{}).get('kernel_cpu_seconds')} for row in samples if row['key']=='nni-balanced-10-l0-d0' and not row['warmup']]
    saved=[]
    for row in successful:
        if row['cell']['mode']=='canonical':
            observed=row['allocations_saved_per_invocation'];expected=2*(row['cell']['leaves']-1)
            saved.append({'key':row['key'],'saved_per_call':observed,'binary_vector_expected_saving':expected,'at_least_expected':all(value>=expected for value in observed)})
    result['series'][name]={'registered_cells':28,'completed_cells':len(successful),'retained_cells':len(rows),
       'all_outputs_and_work_identical':all(row.get('identical_outputs_and_work') for row in successful),
       'no_regression_gate_passes':len(successful)==28 and not regressions,'regressions_above_3_percent':regressions,
       'categories':categories,'canonical_allocation_savings':saved,'small_nni_cell':cell,'small_nni_samples':small,
       'rss_changes_bytes':{row['key']:row['candidate']['process_peak_rss_bytes']-row['baseline']['process_peak_rss_bytes'] for row in successful},
       'cpu_ratios':{row['key']:row['candidate']['kernel_cpu_seconds']/row['baseline']['kernel_cpu_seconds'] for row in successful}}
for name in ['cli-initial-results.json','cli-initial-manifest.json','cli-corrected-results.json','cli-corrected-manifest.json']:
    path=out/name;result[name]=json.loads(path.read_text()) if path.exists() else {'status':'unrun'}
path=out/'sanitizer-sanitizers/verification.json'
result['initial_mixed_sanitizer']=json.loads(path.read_text()) if path.exists() else {'status':'unrun'}
for name in ['sanitizer-full-validation.json','sanitizer-full-validation-initial.json','sanitizer-full-manifest.json']:
    path=out/name;result[name]=json.loads(path.read_text()) if path.exists() else {'status':'unrun'}
for name in ['sanitizer-full-verify.log','sanitizer-full-native-stream-tests.log']:
    path=out/name;result[name]=path.read_text() if path.exists() else 'unrun'
result['artifacts']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [
    out/'build/manifest.json',out/'premeasurement-amendment.json',out/'duration-premeasurement-amendment.json',out/'cli-premeasurement-amendment.json'] if p.exists()}
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({name:{key:value for key,value in entry.items() if key in ['status','completed_cells','no_regression_gate_passes','regressions_above_3_percent','categories']} for name,entry in result['series'].items()},indent=2))
