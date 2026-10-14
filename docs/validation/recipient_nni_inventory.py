"""Record new raw evidence and linked engine bytes without overwriting history."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / 'benchmarks/results'
PRIMARY = RESULTS / 'recipient-nni-heldout'
OUTPUT = PRIMARY / 'preservation-sha256.json'
assert not OUTPUT.exists(), 'Preserve any recorded inventory; verify instead of rewriting'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


files = set()
for name in ['recipient-nni-heldout', 'recipient-nni-followup',
             'fair-recipient-nni-fresh', 'fair-recipient-nni-cache-check']:
    base = RESULTS / name
    files.update(path for path in base.rglob('*') if path.is_file() and path != OUTPUT)
    if not name.startswith('fair-'):
        files.update(ROOT / path for path in read(base/'protocol.json')['binary_sha256'])
        continue
    for row in read(base/'results.json'):
        if row.get('folder'):
            files.update(path for path in Path(row['folder']).rglob('*') if path.is_file())
        if row.get('key'):
            inputs = RESULTS / 'fair-cache/inputs' / row['key']
            files.update(path for path in inputs.rglob('*') if path.is_file())
    for engine in read(base/'protocol.json')['engines'].values():
        if engine['available']:
            files.add(Path(engine['path']))
            files.update(Path(path) for path in engine['libraries'])
values = {}
for path in sorted(files):
    key = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
    values[key] = sha(path)
OUTPUT.write_text(json.dumps(values, indent=2) + '\n')
print(json.dumps(dict(status='inventoried', files=len(values))))
