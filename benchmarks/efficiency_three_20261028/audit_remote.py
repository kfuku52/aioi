"""Audit recovered GNU/Xeon results separately from the Mac timing cohort."""
import collections
import hashlib
import json
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];DATA=Path('/opt/benchmark/user/repos/aioi');BASE=DATA/'benchmarks/results/efficiency-three-20261028'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
sys.path[:0]=[str(DATA/'.bench-deps/dtlx-python'),str(DATA/'.bench-deps/python')]
import jsonschema
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def scientific(value):
    d=json.loads(json.dumps(value))
    for k in ['arguments','git_commit','memory']:d.pop(k,None)
    for k in ['seconds','peak_rss_bytes','backend']:d.get('runtime',{}).pop(k,None)
    for k in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:d.get('solver',{}).pop(k,None)
    p=d.get('parameter_diagnostics') or {}
    for k in list(p):
        if (k.startswith('DTL_') and 'cache' in k) or k in ['DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses','DTL_rate_backend_hits','DTL_rate_score_entry_limit']:p.pop(k)
    return d
validator=jsonschema.Draft202012Validator(read(ROOT/'schemas/run.schema.json'))
build=BASE/'shiro-build-v2';result=read(build/'build-result.json');assert result['passed']
assert all(x['exit_code']==0 for x in read(build/'commands.json'))
native={}
for variant in ['baseline','stream','means','adaptive']:
    assert '100% tests passed' in (build/'logs'/variant/'2.log').read_text()
    native[variant]=len(read(build/'logs'/variant/'inventory.json')['tests'])
checks=collections.Counter();models={}
old_transport=read(BASE/'remote-transport-v2.json');new_transport=read(BASE/'remote-transport.json')
assert [k for k in old_transport['inventory'] if old_transport['inventory'][k]!=new_transport['inventory'].get(k)]==['remote-protocol.json']
for model,epoch in [(m,e) for e in ['', 'mem256'] for m in ['DTL','DTLX']]:
    folder=BASE/('shiro-infer-'+model+('-'+epoch if epoch else ''));r=read(folder/'infer-result.json')
    assert r['host']['source_archive_sha256']==(new_transport if epoch else old_transport)['sha256']
    assert r['binary_archive_sha256']==result['binary_archive_sha256']
    rows=r['rows'];assert [x['variant'] for x in rows]==['baseline','stream','means','adaptive']
    for row in rows:
        run=folder/'results'/row['variant'];assert {x.name:sha(x) for x in run.iterdir() if x.is_file()}==row['inventory'];checks['inventory']+=1
        if row['status']=='failed' and row['exit_code']==5:
            assert 'Process RSS exceeds memory-limit' in (run/'stderr.log').read_text();checks['explicit_RAM_monitor_exit5']+=1
        if row['status'] in ['success','partial']:
            d=read(run/'aioi.run.json');validator.validate(d);assert abs(d['final_reconciliation_log_difference'])<=1e-7
            assert row['peak_rss_bytes'] is not None and row['peak_rss_bytes']<=d['memory']['limit_bytes']
            assert d['memory']['planned_peak_bytes']<=d['memory']['limit_bytes'];checks['schema_final_DTL_memory']+=1
    baseline=rows[0];pairs=[]
    for row in rows[1:]:
        pair=dict(variant=row['variant'],statuses=[baseline['status'],row['status']],assessable=baseline['status']=='success' and row['status']=='success')
        if pair['assessable']:
            a=folder/'results/baseline';b=folder/'results'/row['variant']
            for name in ['aioi.run.json','aioi.diagnostics.json']:assert scientific(read(a/name))==scientific(read(b/name)),(model,row['variant'],name)
            assert (a/'aioi.gene_tree.nwk').read_bytes()==(b/'aioi.gene_tree.nwk').read_bytes()
            assert [json.loads(x) for x in (a/'aioi.search.jsonl').read_text().splitlines()]==[json.loads(x) for x in (b/'aioi.search.jsonl').read_text().splitlines()]
            pair.update(exact=True,wall_ratio=row['wall_seconds']/baseline['wall_seconds'],peak_ratio=row['peak_rss_bytes']/baseline['peak_rss_bytes']);checks['exact_complete_pair']+=1
        pairs.append(pair)
    models[('256MiB' if epoch else '192MiB')+':'+model]=dict(host=r['host'],cell=r['cell'],limits=r['limits'],rows=rows,pairs=pairs,statuses=dict(collections.Counter(x['status'] for x in rows)))
summary=dict(passed=True,native=native,models=models,checks=dict(checks),build_host=result['host'],limits='One descriptive repetition,600s wall and10^9 evaluations, separate from120s/500000-evaluation Mac cohort. Never pool absolute times across hosts.',persistent_files=read(BASE/'shiro-status.json')['file_count'],diagnostic_history=dict(initial_baseline_native='69/70 pass; memory test temporary initializer_list dangling pointer',reduced_original_exit=134,reduced_fixed_exit=0,linux_asan='Tiny diagnostic could not reserve ASan shadow under scheduler virtual-memory limit; no Linux sanitizer success claimed.'))
(BASE/'shiro-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(dict(passed=True,native=native,checks=dict(checks),statuses={k:v['statuses'] for k,v in models.items()}),indent=2))
