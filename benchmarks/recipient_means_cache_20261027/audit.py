"""Independently reread frozen sources, measured inventories and comparisons."""
from collections import Counter
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import sys

from run import ROOT, HERE, f
from cli import strip_accounting

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
BASE=ROOT/'benchmarks/results/recipient-means-cache-20261027'
DEST=ROOT/'docs/validation/recipient-means-cache-20261027'
DEST.mkdir(parents=True,exist_ok=False)
checks=Counter()
initial=f.read(BASE/'initial-source.json')
for name,digest in initial.items():
    assert f.sha(BASE/'baseline-source'/name)==digest
    checks['baseline_source_hash']+=1
changed=[name for name,digest in initial.items() if f.sha(BASE/'candidate-source'/name)!=digest]
assert changed==['include/aioi/reconciliation.hpp','src/reconciliation/undated.cpp']
for name,digest in f.read(BASE/'original-bundle.json').items():
    assert f.sha(ROOT/'aioi_codex_spec_v0.3.0'/name)==digest
    checks['original_bundle_hash']+=1
series={}
for name in ['pilot','confirmation']:
    folder=BASE/name;p=f.read(folder/'protocol.json');rows=f.read(folder/'attempts.json');pairs=f.read(folder/'pairs.json')
    assert len(rows)==160 and len(pairs)==80
    for path,digest in p['scripts'].items():assert f.sha(path)==digest
    for v,e in p['engines'].items():assert f.engine(Path(e['path']))==e
    for v,manifest in p['source_manifests'].items():
        for q,h in manifest.items():assert f.sha(BASE/(v+'-source')/q)==h
    for i,c in enumerate(p['cells']):
        for rep in range(8):
            rr=[r for r in rows if r['cell']==c['id'] and r['repeat']==rep]
            assert {r['variant'] for r in rr}=={'baseline','candidate'}
            assert all(r['status']=='success' for r in rr)
            for r in rr:
                run=folder/'runs'/f'{i:02d}-{rep}-{r["variant"]}'
                assert f.inventory(run)==r['inventory']
                assert f.read(run/'stdout.log')==r['result']
                assert all(math.isfinite(x) for x in r['result']['scores'])
                checks['fixed_process_inventory']+=1
            by={r['variant']:r for r in rr}
            assert by['baseline']['result']['scores']==by['candidate']['result']['scores']
            assert by['baseline']['result']['cache']['joins']==by['candidate']['result']['cache']['joins']
            assert by['baseline']['result']['cache']['subtree_hits']==by['candidate']['result']['cache']['subtree_hits']
            checks['exact_fixed_scores_and_join_hit_counts']+=1
    summary=f.read(folder/'summary.json')
    for c in p['cells']:
        pp=[r for r in pairs if r['cell']==c['id'] and not r['warmup']]
        for pair in pp:
            rr={r['variant']:r for r in rows if r['cell']==c['id'] and r['repeat']==pair['repeat']}
            expected=rr['candidate']['measurement']['wall_seconds']/rr['baseline']['measurement']['wall_seconds']
            assert pair['wall_seconds_ratio']==expected
        assert statistics.median(r['wall_seconds_ratio'] for r in pp)==summary['cells'][c['id']]['wall_seconds_ratio']
        checks['recomputed_cell_ratio']+=1
    primary=[v for k,v in summary['cells'].items() if k.startswith('DTL-')]
    ratio=math.exp(statistics.mean(math.log(v['wall_seconds_ratio']) for v in primary))
    series[name]=dict(primary_DTL_wall_ratio=ratio,primary_improvement_percent=100*(1-ratio),
        adoption_gate=ratio<=.97 and all(v['wall_seconds_ratio']<=1.05 for v in primary),**summary)
    f.dump(DEST/(name+'-summary.json'),series[name])

def signature(folder):
    result={}
    for p in sorted(folder.glob('aioi.*')):
        if not p.is_file():continue
        if p.name in ['aioi.run.json','aioi.diagnostics.json']:
            doc=f.read(p);assert doc['status']=='success' and doc['exit_code']==0
            doc.pop('arguments',None);doc['runtime'].pop('seconds',None);doc['runtime'].pop('peak_rss_bytes',None)
            result[p.name]=f.digest(strip_accounting(doc))
        else:result[p.name]=f.sha(p)
    return result

cli={}
for name in ['cli','transfer-cli']:
    folder=BASE/name;p=f.read(folder/'protocol.json');rows=f.read(folder/'attempts.json');pairs=f.read(folder/'pairs.json')
    for v,e in p['engines'].items():assert f.engine(Path(e['path']))==e
    for r in rows:
        assert r['status']=='success'
        run=Path(r['folder']);inventory=f.inventory(run)
        inventory.pop('recipient-cache-accounting.json',None)
        assert inventory==r['inventory']
        assert signature(run)==r.get('signature',r.get('scientific_signature'))
        checks['CLI_inventory_and_canonical_scientific_signature']+=1
    assert all(r.get('exact',r.get('scientific_equal')) for r in pairs)
    cli[name]=f.read(folder/'summary.json');f.dump(DEST/(name+'-summary.json'),cli[name])
checks_commands=f.read(BASE/'checks/commands.json')
assert all(r['exit_code']==0 for r in checks_commands)
native_log=(BASE/'checks/1.log').read_text()
assert '100% tests passed, 0 tests failed out of 78' in native_log
shutil.copy2(BASE/'checks/1.log',DEST/'native-ctest.log')
profile=f.read(BASE/'post-profile/summary.json')
assert profile['statuses']=={'success':20} and all(r['exact_scores'] for r in profile['checks'])
f.dump(DEST/'profile-summary.json',profile)

spec=importlib.util.spec_from_file_location('recipient_verify_five',ROOT/'benchmarks/sequence_performance_20261026/verify_five.py')
vf=importlib.util.module_from_spec(spec);spec.loader.exec_module(vf)
vf.verify(BASE/'five',DEST/'five-audit.json')
five=f.read(DEST/'five-audit.json');assert five['all_inferences_success']
shutil.copy2(BASE/'five/comparison.md',DEST/'five-comparison.md')
shutil.copy2(BASE/'five/protocol.json',DEST/'five-protocol.json')
shutil.copy2(BASE/'initial-source.json',DEST/'baseline-source.json')
shutil.copy2(BASE/'candidate.patch',DEST/'candidate.patch')
shutil.copy2(BASE/'original-bundle.json',DEST/'original-bundle.json')
shutil.copy2(BASE/'cli-wrapper-protocol.json',DEST/'cli-wrapper-protocol.json')
f.dump(DEST/'candidate-source.json',{n:f.sha(BASE/'candidate-source'/n) for n in initial})
f.dump(DEST/'scripts.json',{str(q.relative_to(ROOT)):f.sha(q) for q in sorted(HERE.glob('*')) if q.is_file()})
result=dict(status='audit-passed',adopted=False,reason='Both DTL primary series fail the prospective 3% minimum benefit; large-species time/RSS regressions; complete CLI control also fails speed gate',
    changed_prototype_sources=changed,native_CTest=dict(passed=78,planned=78),checks=dict(checks),
    fixed_processes=320,baseline_profile_processes=10,post_profile_processes=20,
    complete_CLI_processes=len(f.read(BASE/'cli/attempts.json'))+len(f.read(BASE/'transfer-cli/attempts.json')),
    standing_five_processes=560,standing_five_statuses=five['statuses'],reuse=five['reused'],
    primary_DTL_wall_ratios={k:v['primary_DTL_wall_ratio'] for k,v in series.items()},
    six_cell_control_wall_ratio=cli['cli']['aggregate_wall_ratio'],
    retained_pre_inference_failures=[dict(stage='transfer-cli harness import',count=1,
        log=str(BASE/'transfer-cli-first-import-failure.log'),reason='Generic module name run resolved to benchmarks/generax/run.py after sys.path insertion; import order corrected before any inference')],
    scope='Frozen unpublished working-tree baseline and an isolated rejected prototype; no production source adoption; concurrent eta/cache-lookup study excluded',
    limitations=['Synthetic fixed-reconciliation cells are not converged inference','Whole-command transfer panel has two existing families and three repeats','Standing five panel has one repeat and shared wall ceilings, not matched consumed time/evaluations','Shared Apple arm64 host retains an unrelated one-CPU long inference','ASan/UBSan, Linux/x86 and full 1000-species/10000-gene ML convergence not tested in this experiment'])
f.dump(DEST/'audit.json',result)
print(json.dumps(result,indent=2),flush=True)
