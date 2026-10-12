"""Posthoc same-cap sequence-only ablation; not part of the frozen primary study."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from dtlx_improved_run import run

parent=ROOT/'benchmarks/results/msc-mechanism-study'
base=ROOT/'benchmarks/results/msc-sequence-ablation'
exe=ROOT/'install-dtlx-improved/bin/aioi'
assert not (base/'protocol.json').exists()
base.mkdir(parents=True)
data=json.loads((parent/'datasets.json').read_text())
(base/'protocol.json').write_text(json.dumps(dict(posthoc=True,not_unseen_test=True,
    inputs='all 192 prior inputs, no selection',algorithm='native infer reconciliation none, same SPR5/K24/all-root/500k/60s/1thread caps',
    executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),no_other_timing_processes=True),indent=2)+'\n')
rows=[]
for d in data:
    rows.append(run(d,'sequence_only',dict(executable=str(exe),model='none',arguments=['--root-support','off']),base))
    (base/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(dict(runs=len(rows),status_counts={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})})))
