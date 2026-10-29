"""Freeze the pre-experiment working source without touching historical runs."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'benchmarks/results/dtlx-speed-validation-20261027'
OUT.mkdir(parents=True, exist_ok=False)
paths = subprocess.check_output(['git', 'ls-files', '-co', '--exclude-standard', '-z'], cwd=ROOT).decode().split('\0')
selected = []
for name in sorted(set(paths)):
    p = Path(name)
    if not name or not (ROOT/p).is_file():
        continue
    if (len(p.parts)==1 or p.parts[0] in {'src','include','cmake','tests','schemas','reference','examples','licenses','packaging'}
            or (p.parts[0]=='benchmarks' and len(p.parts)==2 and p.suffix in {'.cpp','.hpp'})):
        selected.append(p)
manifest = {}
for p in selected:
    content = (ROOT/p).read_bytes()
    manifest[str(p)] = hashlib.sha256(content).hexdigest()
    for variant in ['baseline-source', 'candidate-source']:
        q = OUT/variant/p
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(content)
(OUT/'initial-source.json').write_text(json.dumps(manifest, indent=2)+'\n')
(OUT/'initial-status.txt').write_bytes(subprocess.check_output(['git','status','--short'], cwd=ROOT))
bundle = ROOT/'aioi_codex_spec_v0.3.0'
(OUT/'original-bundle.json').write_text(json.dumps({str(p.relative_to(bundle)):hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(bundle.rglob('*')) if p.is_file()}, indent=2)+'\n')
print(f'Frozen {len(manifest)} source files in {OUT}')
