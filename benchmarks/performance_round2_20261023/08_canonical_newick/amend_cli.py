#!/usr/bin/env python3
"""Preserve rejected CLI evidence; remove one invalid fixed-mode option."""
from pathlib import Path
import hashlib,json,os
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
root=Path(__file__).resolve().parents[3]
here=Path(__file__).resolve().parent
out=root/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
target=out/'cli-premeasurement-amendment.json'
assert not target.exists(),'Preserve existing CLI amendment.'
script=here/'cli.py';old=script.read_bytes()
new=old.decode().replace(",'--sequence-seed','off'",'').encode()
assert new!=old
(out/'cli-before-fixed-mode-amendment.py').write_bytes(old)
script.write_bytes(new)
protocol=root/'docs/performance_round2_20261023/08_canonical_newick/protocol.md'
old_protocol=protocol.read_bytes();(out/'protocol-before-cli-amendment.md').write_bytes(old_protocol)
protocol.write_text(old_protocol.decode()+'''\nBefore corrected CLI timing: preserve all 32 failed cli-initial processes (both
binaries reject --sequence-seed off with fixed parameter mode). Remove only the
invalid --sequence-seed off option, retaining fixed mode, inputs, models, limits,
threads, seed, warmups, repeats and every other argument. Fixed mode does not run
ML sequence seeding. Record this compatibility correction and run cli-corrected
as a fresh series. Failed attempts remain in their original denominator; no
performance claim may use rejected commands.\n''')
sha=lambda b:hashlib.sha256(b).hexdigest()
target.write_text(json.dumps({'before_corrected_cli_timing':True,'failed_prior_processes':32,
 'reason':'Both binaries explicitly reject sequence-seed option outside ML parameter mode.',
 'change':'Remove --sequence-seed off only; retain parameter-mode fixed and all other workload settings.',
 'old_cli_script_sha256':sha(old),'new_cli_script_sha256':sha(new),'old_protocol_sha256':sha(old_protocol),
 'new_protocol_sha256':sha(protocol.read_bytes()),'prior_failures_retained':True},indent=2)+'\n')
print('Registered fixed-mode CLI correction; prior failures retained.')
