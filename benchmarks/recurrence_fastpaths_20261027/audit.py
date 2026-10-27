"""Reread all saved process inventories and recompute exact pairs and gates."""
from collections import Counter
import math
import os
from pathlib import Path
import shutil
import statistics
from run import ROOT,HERE,BASE,f
from full_cli import signature
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
DEST=ROOT/'docs/validation/recurrence-fastpaths-20261027';DEST.mkdir(parents=True,exist_ok=True)
checks=Counter();initial=f.read(BASE/'initial-source.json')
probe=f.read(BASE/'gradient-probe-validation.json');assert probe['measurement']['status']=='success'
assert f.inventory(BASE/'gradient-probe-validation')==probe['inventory']
shutil.copy2(BASE/'gradient-probe-validation/stdout.log',DEST/'baseline-gradient-probe.log')
f.dump(DEST/'baseline-gradient-probe.json',probe)
for name,h in initial.items():
    assert f.sha(BASE/'baseline-source'/name)==h;checks['baseline_source_hash']+=1
changed=[name for name,h in initial.items() if f.sha(BASE/'abcd4-source'/name)!=h]
assert set(changed)=={'include/aioi/reconciliation.hpp','include/aioi/detail/tree_transfer_solve.hpp','src/reconciliation/undated.cpp','src/numerics/tree_transfer_solve.cpp'}
for name in changed:assert f.sha(ROOT/name)==initial[name],'Live source changed concurrently; inspect before claiming no adoption'
old=(ROOT/'build-recurrence-baseline-20261027/CMakeFiles/aioi_core.dir/flags.make').read_text()
new=(ROOT/'build-recurrence-release-v4-20261027/CMakeFiles/aioi_core.dir/flags.make').read_text()
assert old.replace('baseline-source','final-v4-source')==new
f.dump(DEST/'flags.json',dict(baseline=old,candidate=new,equal_after_source_path_relocation=True))
for name,h in f.read(BASE/'original-bundle.json').items():
    assert f.sha(ROOT/'aioi_codex_spec_v0.3.0'/name)==h
    assert f.sha(BASE/'final-v4-source/aioi_codex_spec_v0.3.0'/name)==h;checks['original_bundle_hash']+=1
for name,h in f.read(BASE/'final-v4-source-uniform-tests.json').items():
    assert f.sha(BASE/'final-v4-source'/name)==h;checks['final_source_hash']+=1
for name in changed:assert f.sha(BASE/'final-v4-source'/name)==f.sha(BASE/'abcd4-source'/name)
# Final engine and overlay driver use the actual ordinary CMake archive.
assert f.sha(BASE/'engines/abcd4/libaioi_core.a')==f.sha(ROOT/'build-recurrence-release-v4-20261027/libaioi_core.a')
assert f.sha(BASE/'engines/abcd4/aioi')==f.sha(ROOT/'build-recurrence-release-v4-20261027/aioi')
series={};statuses=Counter()
for folder in sorted(BASE.iterdir()):
    if not (folder/'attempts.json').is_file() or not (folder/'summary.json').is_file() or not (folder/'pairs.json').is_file():continue
    rows=f.read(folder/'attempts.json');pairs=f.read(folder/'pairs.json');p=f.read(folder/'protocol.json');s=f.read(folder/'summary.json')
    assert len(rows)==s['planned'];actual=Counter(r['status'] for r in rows);assert dict(actual)==s['statuses'];statuses.update(actual)
    assert len(pairs)*2==len(rows)
    if 'cells' in p:assert len(rows)==2*len(p['cells'])*(p['repeats']+1)
    else:
        suite=p['suite']
        expected=2*sum(1+p['repetition_amendment']['pair_counts'][d['id']+'|'+m] if 'repetition_amendment' in p else 1+p['repeats']
            for d in suite['inputs'] for m in suite['methods'])
        assert len(rows)==expected
    for path,h in p.get('scripts',p.get('script_sha256',{})).items():assert f.sha(path)==h
    for v,e in p['engines'].items():assert f.engine(Path(e['path']))==e
    for v,manifest in p.get('sources',{}).items():
        for name,h in manifest.items():assert f.sha(BASE/(v+'-source')/name)==h
    for r in rows:
        assert r['status']=='success';run=Path(r.get('folder',r['measurement'].get('folder','')))
        assert f.inventory(run)==r['inventory'];checks['process_inventory']+=1
        if 'signature' in r:assert signature(run)==r['signature'];checks['CLI_scientific_signature']+=1
        elif 'result' in r:assert f.read(run/'stdout.log')==r['result'];checks['fixed_result_reread']+=1
    groupkeys=['dataset','method'] if 'dataset' in rows[0] else ['cell']
    assert len({tuple(r[k] for k in groupkeys+['repeat','variant']) for r in rows})==len(rows)
    assert len({tuple(r[k] for k in groupkeys+['repeat']) for r in pairs})==len(pairs)
    if 'signature' in rows[0]:
        for group in {tuple(r[k] for k in groupkeys) for r in rows}:
            assert len({f.digest(r['signature']) for r in rows if tuple(r[k] for k in groupkeys)==group})==1
    variants=list(p['engines'])
    for pair in pairs:
        rr=[r for r in rows if all(r[k]==pair[k] for k in groupkeys+['repeat'])]
        assert len(rr)==2
        by={r['variant']:r for r in rr};a,b=[by[v] for v in variants]
        if 'signature' in a:exact=a['signature']==b['signature']
        else:
            keys=['values','cache'] if 'values' in a['result'] else ['checksum','solves']
            exact=all(a['result'][key]==b['result'][key] for key in keys)
        assert exact and pair['exact'];checks['exact_pair']+=1
        for key in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
            x,y=[r['measurement'][key] for r in [a,b]];assert pair[key+'_ratio']==(y/x if x and y else None)
        if 'inner_ratio' in pair:assert pair['inner_ratio']==b['result']['seconds']/a['result']['seconds']
    cells=s['cells'].values() if isinstance(s['cells'],dict) else s['cells']
    for name,cell in (s['cells'].items() if isinstance(s['cells'],dict) else [(None,x) for x in s['cells']]):
        pp=[r for r in pairs if not r['warmup'] and (r['cell']==name if name else all(r[k]==cell[k] for k in groupkeys))]
        assert cell['pairs']==len(pp) and cell['exact']==len(pp)
        for key in ['wall_seconds_ratio','cpu_seconds_ratio','process_peak_rss_bytes_ratio']:
            values=[r[key] for r in pp if r[key] is not None];assert cell[key]==(statistics.median(values) if values else None)
        checks['recomputed_cell_ratio']+=1
    if 'aggregate_wall_ratio' in s:
        ratio=statistics.geometric_mean(c['wall_seconds_ratio'] for c in cells)
        assert math.isclose(ratio,s['aggregate_wall_ratio'],abs_tol=1e-15)
        gate=ratio<=.97 and all(c['wall_seconds_ratio']<=1.05 and c['process_peak_rss_bytes_ratio']<=1.10 for c in s['cells'])
        assert gate==s['gate']
    elif 'target_wall_ratio' in s:
        targets=[c for c in s['cells'].values() if any(v in p['variant'] for v in c['targets'])]
        ratio=statistics.geometric_mean(c['wall_seconds_ratio'] for c in targets)
        assert math.isclose(ratio,s['target_wall_ratio'],abs_tol=1e-15)
        assert s['gate']==(ratio<=.97 and all(c['wall_seconds_ratio']<=1.05 for c in s['cells'].values()))
    elif 'gate' in s:
        assert s['gate']==(all(c['inner_ratio']<=1.05 for c in s['cells'].values()) and statistics.geometric_mean(c['inner_ratio'] for c in s['cells'].values())<=.95)
    series[folder.name]=s;f.dump(DEST/(folder.name+'-summary.json'),s)
for folder in sorted((BASE/'validation').iterdir()):
    result=f.read(folder/'summary.json')
    for name,entry in result.items():
        hashes=[]
        for record in entry['records'].values():
            assert record['status']=='success';run=Path(record['measurement']['folder'])
            assert f.inventory(run)==record['inventory'];hashes.append(f.sha(run/'stdout.log'));checks['differential_inventory']+=1
        assert len(set(hashes))==1 and entry['exact_transcript'];checks['exact_differential_transcript']+=1
    f.dump(DEST/('differential-'+folder.name+'.json'),result)
for name in ['c-fair-pilot','c-owned-fair']:
    assert series[name]['gate']
    gate=f.read(BASE/name/'verification.json');assert gate['exact']
    for record in gate['records'].values():
        run=Path(record['measurement']['folder']);assert f.inventory(run)==record['inventory']
        assert f.sha(run/'stdout.log')==record['sha256'];checks['strict_batch_verification']+=1
    f.dump(DEST/(name+'-verification.json'),gate)
for mode,number in [('release',85),('sanitize',73)]:
    src=BASE/('final-v4c-release' if mode=='release' else 'final-v4-sanitize');commands=f.read(src/'commands.json')
    assert len(commands)==(2 if mode=='release' else 3) and all(r['exit_code']==0 for r in commands)
    log=src/('1.log' if mode=='release' else '2.log');assert f'100% tests passed, 0 tests failed out of {number}' in log.read_text()
    shutil.copy2(log,DEST/(mode+'-ctest.log'));shutil.copy2(src/'commands.json',DEST/(mode+'-commands.json'))
five=f.read(BASE/'five-audit.json');assert five['status']=='audit-passed' and five['all_inferences_success']
for name in ['five-audit.json','final-v4-source.json','final-v4-source-uniform-tests.json','original-bundle.json','initial-source.json','long-series-amendment.json']:
    shutil.copy2(BASE/name,DEST/name)
for name in ['summary.json','protocol.json','comparison.md']:shutil.copy2(BASE/'five'/name,DEST/('five-'+name))
shutil.copy2(BASE/'abcd4.patch',DEST/'prototype.patch')
shutil.copy2(BASE/'final-release/2.log',DEST/'initial-release-failures.log')
shutil.copy2(BASE/'final-v4-release/2.log',DEST/'copy-test-initial-failure.log')
f.dump(DEST/'scripts.json',{str(q.relative_to(ROOT)):f.sha(q) for q in sorted(HERE.iterdir()) if q.is_file()})
eligible=all(series[k]['gate'] for k in ['abcd4-pilot','abcd4-confirmation','final-cli-long-pilot','final-cli-long-confirmation'])
f.dump(DEST/'audit.json',dict(status='audit-passed',eligible_for_adoption=eligible,adopted=False,changed_prototype_sources=changed,
    checks=dict(checks),paired_process_statuses=dict(statuses),standing_statuses=five['statuses'],standing_reused=five['reused'],
    final_release_CTest=85,final_sanitizer_CTest=73,
    sanitizer_settings=dict(build='Debug -O1 -g',ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'),
    retained_failures=['Initial Release82/85: scalar cold retained-memory regression; isolated bundle fixture omission; first-order boundary derivative truncation (also in baseline). Logs/source preserved; all3 resolved in finalv4.',
    'V4 additional copy test assumed unconditional acceptance of a uniform RHS; failure retained. That exact RHS was added to scalar/batch acceptance/recovery corpus. Copy checks now use equations accepted by the scalar gate; final85/85 passes. Two dependent finish attempts stopped before inference on failed prerequisite receipts; the queued intermediate finish was cancelled before starting.',
    'All failed performance gates remain in series summaries; no excluded timing samples.'],
    limits=['Shared macOS arm64 M2 Max host retains an unrelated one-CPU inference',
    'Fixed panels are synthetic work, not ML convergence; baseline-calibrated pass cap20000 may leave fast cells short',
    'Complete15-cell panel reuses4 archived DNA families and1AA fixture; two series,35/7 measured pairs',
    '32-species derived control is performance-only, not a new accuracy cohort',
    'Standing112-input/20-family/all-five panel has1repeat; equal60s wall ceilings do not match consumed CPU/time/evaluations',
    'Linux/x86 and full1000-species/10000-gene convergence not tested']))
print('Audit passed; eligible=',eligible,'checks=',dict(checks),flush=True)
