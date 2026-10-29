"""Resume the unchanged release after repairing the Linux reference collector."""
import datetime
from pathlib import Path
import subprocess
import sys
import time
import fair_compare as f

base=Path(sys.argv[1]).resolve();cmake=Path(sys.executable).parent
release=base/'release';receipt=f.read(release/'receipt.json')
assert receipt['status']=='incomplete' and receipt['commands'][-1]['name']=='reference-tests' and receipt['commands'][-1]['exit_code']==8
assert all(r['exit_code']==0 for r in receipt['commands'][:-1])
assert all(f.sha(f.ROOT/name)==h for name,h in receipt['source'].items())
before=release/'receipt-before-reference-collector-repair.json'
assert not before.exists();before.write_bytes((release/'receipt.json').read_bytes())
command=[str(cmake/'ctest'),'--test-dir',str(release/'build'),'--output-on-failure','--parallel','4']
started=time.monotonic()
with (release/'reference-tests-linux-retry.log').open('x') as log:
    result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
receipt['commands'].append(dict(name='reference-tests-linux-retry',argv=command,exit_code=result.returncode,wall_seconds=time.monotonic()-started))
receipt['reference_collector_repair']=dict(reason='Three reference tests completed indicator/decoder calculations but failed while recording engine identity through macOS otool on Linux; explicitly install existing GNU collector',helper='benchmarks/generax/event_decision_verify.py',helper_sha256=f.sha(f.ROOT/'benchmarks/generax/event_decision_verify.py'),retry_driver_sha256=f.sha(__file__),first_attempt_receipt_sha256=f.sha(before),native_binary_unchanged=True)
if result.returncode==0:
    assert all(f.sha(f.ROOT/name)==h for name,h in receipt['source'].items())
    receipt.update(status='pass',binary_sha256=f.sha(release/'build/aioi'),completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
f.dump(release/'receipt.json',receipt)
raise SystemExit(result.returncode)
