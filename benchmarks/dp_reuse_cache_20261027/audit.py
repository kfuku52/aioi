"""Reread fixed inputs, engine bytes, inventories and scientific transcripts."""
from collections import Counter
import json
from pathlib import Path
import sys
from study import ROOT,OUT,f

out=OUT/'audit';out.mkdir(parents=True,exist_ok=False)
registration=f.read(OUT/'registration.json')
source=f.read(OUT/'initial-source.json')
assert all(f.sha(OUT/'baseline-source'/p)==sha for p,sha in source.items())
bundle=ROOT/'aioi_codex_spec_v0.3.0'
assert {str(p.relative_to(bundle)):f.sha(p) for p in sorted(bundle.rglob('*')) if p.is_file()}==f.read(OUT/'original-bundle.json')
assert all({k:f.sha(v) for k,v in d['paths'].items()}==registration['inputs'][d['id']] for d in registration['cells'])

summaries={}
for folder in [p for p in OUT.iterdir() if p.is_dir() and (p/'attempts.json').exists()]:
    rows=f.read(folder/'attempts.json');protocol=f.read(folder/'protocol.json')
    for r in rows:
        assert r['status'] not in ['running','not-run'],'Incomplete planned slot retained; wait for execution'
        location=Path(r['measurement']['folder'])
        assert f.inventory(location)==r['inventory'],'Output inventory changed'
        if 'signature' not in r:continue
        for name,sha in r['signature'].items():
            if name.endswith('.json'):
                assert f.digest(f.read(location/(name+'.normalized')))==sha
            else:assert f.sha(location/name)==sha
        for name in ['aioi.run.json','aioi.diagnostics.json']:
            raw=f.read(location/name);normalized=f.read(location/(name+'.normalized'))
            # Independent invariant subset: none of these fields can be excluded.
            for key in ['model','scores','reconciliation_state','reconciliation_state_sha256',
                        'final_reconciliation_log_difference','substitution_Q','root_support','warnings']:
                assert raw.get(key)==normalized.get(key),key
            for key in ['evaluations','accepted_moves','branch_updates','rounds','stop_reason',
                        'root_candidates','root_eta_evaluations','topology_candidates','candidate_refinements']:
                assert raw.get('search',{}).get(key)==normalized.get('search',{}).get(key),key
    summaries[folder.name]=dict(planned=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
                                signatures=sum('signature' in r for r in rows))
    engines=protocol.get('engines',{'baseline':protocol.get('engine')})
    for engine in engines.values():
        if engine:
            path=engine.get('path',engine.get('executable'))
            if path:assert f.engine(Path(path))==engine

f.dump(out/'summary.json',dict(passed=True,frozen_native_files=len(source),original_bundle_files=len(f.read(OUT/'original-bundle.json')),
                             datasets=len(registration['cells']),panels=summaries))
print(json.dumps(f.read(out/'summary.json')),flush=True)
