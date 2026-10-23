#!/usr/bin/env python3
"""Freeze confirmation multipliers from initial BASELINE durations alone."""
from pathlib import Path
import hashlib,json,math,os
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
root=Path(__file__).resolve().parents[3]
out=root/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
target=out/'duration-confirmation-plan.json'
assert not target.exists(),'Preserve an existing registered plan.'
source=out/'initial/summary.json'
rows=json.loads(source.read_text());assert len(rows)==28
cells=[]
for row in rows:
    duration=row['baseline']['kernel_wall_seconds'];original=row['cell']['iterations']
    multiplier=max(1,math.ceil(.5/duration))
    cells.append({'key':row['key'],'original_iterations':original,'baseline_initial_median_kernel_wall_seconds':duration,
                  'fixed_multiplier':multiplier,'planned_iterations':original*multiplier})
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
target.write_text(json.dumps({'before_duration_confirmation_timing':True,'source':str(source),'source_sha256':sha(source),
 'rule':'max(1,ceil(0.5 / initial BASELINE median kernel wall seconds)); never consult candidate performance',
 'target_baseline_seconds':.5,'gates_repeats_cells_unchanged':True,'cells':cells,
 'binary_hashes':{name:sha(out/'build'/name) for name in ['baseline','candidate']}},indent=2)+'\n')
protocol=root/'docs/performance_round2_20261023/08_canonical_newick/protocol.md'
old=protocol.read_bytes();(out/'protocol-before-duration-amendment.md').write_bytes(old)
protocol.write_text(old.decode()+'''\nPremeasurement duration amendment: preserve the original second series, and add
an independent duration-confirmation series with the same 28 cells, one warmup,
seven alternating pairs, and unchanged 3% regression threshold. Set each cell's
fixed iteration multiplier to max(1, ceil(0.5 / initial BASELINE median kernel
wall seconds)); candidate times cannot affect this rule. Freeze all multipliers
and input/binary hashes in duration-confirmation-plan.json before this series.
The longer series resolves sub-millisecond control/candidate-cell noise without
removing the original regression or weakening the gate.\n''')
(out/'duration-premeasurement-amendment.json').write_text(json.dumps({'old_protocol_sha256':hashlib.sha256(old).hexdigest(),
 'new_protocol_sha256':sha(protocol),'duration_plan_sha256':sha(target),'before_duration_confirmation_timing':True,
 'gates_repeats_cells_unchanged':True},indent=2)+'\n')
print('Registered 28 fixed baseline-only duration multipliers.')
