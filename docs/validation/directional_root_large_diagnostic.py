"""Post-primary diagnostic replay; longer watchdog never changes60s statuses."""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from directional_root_study import KERNEL,read,dump,sha,frozen
from directional_root_returns import command
from final_aggregation_agreement import agreement,numeric_agreement
from fair_compare import execute

base=ROOT/'benchmarks/results/directional-root-heldout';frozen(base)
primary_hashes={name:sha(base/name) for name in ['return-results.json','equal-work-results.json','equal-time-results.json','kernel-results.json','scale-results.json']}
c=next(c for c in read(base/'return-cases.json') if c['id']=='root-prefix-0')
folder=base/'diagnostics'/'baseline-prefix32-extended'
r=read(folder/'result.json') if (folder/'result.json').exists() else execute(command(c,'baseline',folder),folder,time.perf_counter()+300)
assert read(folder/'command.json')==command(c,'baseline',folder)
assert r['exit_code'] in [0,6] and r['finished_before_deadline']
a=read(folder/'aioi.run.json');new=base/'returns'/'root-prefix-0'/'directional';b=read(new/'aioi.run.json')
delta=agreement(a,b);assert a['search']['evaluations']==b['search']['evaluations']==32
assert (folder/'aioi.gene_tree.nwk').read_bytes()==(new/'aioi.gene_tree.nwk').read_bytes()
traces=[[json.loads(x) for x in (d/'aioi.search.jsonl').read_text().splitlines()] for d in [folder,new]]
trace_delta=numeric_agreement(*traces)
r.update(diagnostic_only=True,case=c['id'],watchdog_seconds=300,matched_total_counted=33,maximum_score_difference=delta,maximum_trace_numeric_difference=trace_delta,primary_old_status='timeout',primary_new_status='partial')
dump(folder/'result.json',r)
first=base/'diagnostics'/'full-root-kernel-profile'
assert read(first/'command.json')==[str(KERNEL),'reuse','1000','1000','1997','1']
first_record=dict(status='incomplete_collector_record',scope='Diagnostic only',watchdog_seconds=60,stdout_empty=(first/'stdout.log').stat().st_size==0,reported_time_l_real_seconds=60.00,exact_wall_seconds=None,exact_exit_code=None,stderr_sha256=sha(first/'stderr.log'),command_sha256=sha(first/'command.json'),reason='The initial helper asserted completion before saving the collector object. Raw logs show60.00s abnormal termination; preserve this attempt and confirm with a fresh complete collector record.')
dump(first/'incomplete-collector-record.json',first_record)
folder=base/'diagnostics'/'full-root-kernel-profile-confirmation'
q=execute([str(KERNEL),'reuse','1000','1000','1997','1'],folder,time.perf_counter()+60)
dump(folder/'result.json',q)
assert q['status'] in ['success','timeout']
if q['exit_code']==0:
    q['kernel']=json.loads((folder/'stdout.log').read_text());k=q['kernel']
    assert k['evaluations']==1997 and k['directional_peak_bytes']<=128*1024*1024 and k['peak_working_bytes']>k['released_working_bytes']
    ph=k['profile']['phases'];assert abs(sum(x['exclusive_seconds'] for x in ph.values())-ph['run']['inclusive_seconds'])<1e-6
q.update(diagnostic_only=True,scope='Fixed-rate root reconciliation only; different declared synthetic modulo7 mapping, no sequence/NNI/final verifier. Do not subtract this RSS from whole-CLI RSS as an exact phase estimate.')
dump(folder/'result.json',q)
frozen(base)
assert primary_hashes=={name:sha(base/name) for name in primary_hashes}
out=dict(status='verified',helper_sha256=sha(Path(__file__)),primary_results_unchanged=True,baseline_extended_replay=r,full_root_kernel=q,first_incomplete_collector_record=first_record)
dump(ROOT/'docs/validation/directional-root-large-diagnostic.json',out)
print(json.dumps(dict(status='verified',matched_count=33,score_difference=delta,extended_baseline_seconds=r['wall_seconds'],full_root_kernel_seconds=q['wall_seconds'],full_root_kernel_rss=q['process_peak_rss_bytes'])),flush=True)
