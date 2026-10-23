#!/usr/bin/env python3
"""Verify complete inventories and aggregate every preregistered cell."""
from pathlib import Path
import hashlib
import json
import os
import statistics

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/04_transition_storage'
REG=ROOT/'docs/performance_round2_20261023/04_transition_storage/registration.json'
registration=json.loads(REG.read_text())
folder=OUT/'measure-first'
raw=json.loads((folder/'raw.json').read_text())
pairs=json.loads((folder/'pairs.json').read_text())
summary=json.loads((folder/'summary.json').read_text())
assert len(raw)==128 and len(pairs)==64 and summary['processes']==128
assert len({(x['cell'],x['repetition'],x['variant']) for x in raw})==128
for row in raw:
    prefix=folder/(row['cell']+'-'+str(row['repetition'])+'-'+row['variant'])
    assert row['exit_code']==0
    assert row['metrics']==json.loads(prefix.with_suffix('.stdout').read_text())
    assert prefix.with_suffix('.stderr').is_file()
    assert hashlib.sha256(Path(row['command'][0]).read_bytes()).hexdigest()==row['binary_sha256']
    assert hashlib.sha256(REG.read_bytes()).hexdigest()==row['registration_sha256']
assert all(p['valid'] and p['exact'] and p['allocations_saved_per_matrix_update']==5 for p in pairs)
manifest=json.loads((OUT/'binary-manifest.json').read_text())
for name,expected in manifest.items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
cells=[]
for cell in registration['cells']:
    selected=[row for row in raw if row['cell']==cell['name'] and not row['warmup']]
    record=dict(cell=cell['name'],paired=next(x for x in summary['cells'] if x['cell']==cell['name']))
    primary='native_prepare_seconds' if cell['mode']=='native' else 'sequence_evaluate_seconds'
    record['primary_metric']=primary
    for variant in ['baseline','candidate']:
        rows=[x for x in selected if x['variant']==variant]
        assert len(rows)==7
        record[variant]={key:statistics.median(x['metrics'][key] for x in rows) for key in [primary,'public_call_seconds','cpu_seconds','peak_rss_bytes','cpp_allocations','matrix_updates']}
        record[variant]['process_wall_seconds']=statistics.median(x['process_wall_seconds'] for x in rows)
    cells.append(record)
failed=[x['cell'] for x in cells if x['paired']['median_paired_primary_seconds_ratio']>1.03]
result=dict(status='REJECTED',reason='Unchanged no-more-than-3-percent median wall-regression gate failed; no second timing, sanitizer, or CLI performance execution.',planned_processes=128,completed_processes=128,failed_processes=0,exact_pairs_including_warmup=64,exact_measured_pairs=56,gate_failures=failed,cells=cells)
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
inventory={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='inventory.json'}
(OUT/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
print(json.dumps(result,indent=2))
