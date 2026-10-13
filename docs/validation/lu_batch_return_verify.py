"""Independent audit of all1000/1000 return/timeout rows and diagnostic replays."""
import json,re,sys,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import jsonschema
from lu_batch_study import read,dump,frozen
from lu_batch_returns import command
base=ROOT/'benchmarks/results/lu-batch-heldout';frozen(base);rows=read(base/'return-results.json');cases={r['id']:r for r in read(base/'return-cases.json')};checks=collections.Counter()
assert len(rows)==14
for r in rows:
    folder=Path(r['folder']);assert read(folder/'command.json')==command(cases[r['case']],r['method'],folder)
    checks['exact_declared_commands']+=1
    match=re.search(r'([0-9]+)\s+maximum resident set size',(folder/'stderr.log').read_text())
    assert match and int(match[1])==r['process_peak_rss_bytes'] and not r['resource_fallback'];checks['exact_RSS_including_timeouts']+=1
    if not r['returned_verified']:continue
    assert r['exit_code'] in [0,6] and r['finished_before_deadline'];v=read(folder/'aioi.run.json');jsonschema.validate(v,read(ROOT/'schemas/run.schema.json'))
    assert v['scores']['feasible'] and v['runtime']['species']==v['runtime']['sequences']==1000 and v['runtime']['threads']==1
    assert v['search']['final_verification_evaluations']==1 and v['solver']['final_reconciliation_verifier']==('fresh_uncached_dense_LU_positive_sibling_subtree_sums' if r['method']=='baseline' else 'fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums')
    assert r['total_counted']==v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
    checks['complete_finite_schema_verified_outputs']+=1
    if r['mode']=='evaluate':assert r['total_counted']==2 and v['model']['parameter_mode']=='fixed'
    if r['mode']=='ML':assert r['total_counted']<=1024 and v['search']['stop_reason']=='max-evaluations'
oracle=read(ROOT/'docs/validation/lu-batch-large-oracle.json');assert oracle['status']=='verified' and oracle['primary_results_unchanged']
for r in oracle['rows']:
    assert r['diagnostic_only'] and r['primary_status_preserved'] and r['maximum_score_difference']<=1e-7
    assert next(a for a in rows if a['case']==r['case'] and a['method']=='batch')['returned_verified']
    checks['old_dense_diagnostic_replays']+=1
dump(ROOT/'docs/validation/lu-batch-return-verification.json',dict(status='verified',checks=dict(checks),primary_statuses=dict(collections.Counter(r['status'] for r in rows))))
print(json.dumps(dict(status='verified',checks=dict(checks))))
