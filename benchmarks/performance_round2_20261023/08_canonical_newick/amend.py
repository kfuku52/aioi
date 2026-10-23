#!/usr/bin/env python3
"""Record the allocation measurement correction before the first measurement."""
from pathlib import Path
import hashlib,json,os
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
root=Path(__file__).resolve().parents[3]
out=root/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
protocol=root/'docs/performance_round2_20261023/08_canonical_newick/protocol.md'
target=out/'premeasurement-amendment.json'
if target.exists():
    print('Premeasurement allocation amendment already recorded.')
    raise SystemExit(0)
assert not list(out.glob('*/raw.json')),'Cannot amend after measurements.'
old=protocol.read_bytes()
new=old.decode().replace('The driver prints elapsed kernel wall/CPU time, allocation count, emitted-byte',
'''Allocation counting is an untimed one-invocation probe before each timed loop;
the timed loop disables counting. It retains allocation-probe iterations/counts
and allocations per invocation separately from elapsed kernel wall/CPU time.
This avoids making removed allocations artificially expensive in the comparison.
The driver also prints emitted-byte''').encode()
assert new!=old
out.mkdir(parents=True,exist_ok=True)
(out/'protocol-before-allocation-amendment.md').write_bytes(old)
protocol.write_bytes(new)
sha=lambda data:hashlib.sha256(data).hexdigest()
target.write_text(json.dumps({'old_protocol_sha256':sha(old),'new_protocol_sha256':sha(new),
 'reason':'Count allocations outside timed loop to avoid instrumentation proportional to eliminated allocations.',
 'before_timing':True,'workloads_gates_repeats_unchanged':True},indent=2)+'\n')
print('Recorded premeasurement allocation amendment.')
