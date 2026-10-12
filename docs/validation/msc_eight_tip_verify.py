"""Extend independent dense/native comparison to five real eight-tip MSC draws."""
import json
import math
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
from msc_reference_verify import native, dense_msc
from dtlx_generate import nested, newick

base = ROOT / 'benchmarks/results/msc-eight-tip-validation'
assert not (base / 'verification.json').exists()
base.mkdir(parents=True, exist_ok=True)
old = ROOT / 'benchmarks/results/dtlx-improved-heldout'
rows = []; maximum = 0
for d in json.loads((old / 'datasets.json').read_text()):
    if d['suite'] != 'MSC' or d['species'] != 8 or d['sites'] != 100 or d['start'] != 'NJ': continue
    folder = Path(d['directory']); history = json.loads((folder / 'history.json').read_text())
    species = nested((folder / 'species.nwk').read_text())
    def scale(n):
        n['length'] /= history['population_size']
        for c in n['children']: scale(c)
    scale(species); text = newick(species)
    mapping = dict(line.split() for line in (folder / 'mapping.tsv').read_text().splitlines()[1:])
    tree = Path(d['truth']).read_text().strip()
    got = native(ROOT / '.validation/dtlx-identifiability/aioi_msc_reference', base,
                 text, mapping, {'truth': tree}, d['family'])['truth']
    independent = dense_msc(text, tree, mapping)
    delta = abs(got['log_probability'] - math.log(independent)); maximum = max(maximum, delta)
    assert delta < 2e-9, (d['family'], delta)
    rows.append(dict(family=d['family'], native_log_probability=got['log_probability'], dense_log_probability=math.log(independent),
                     delta=delta, native_maximum_states=got['maximum_states']))
assert len(rows) == 5
record = dict(status='passed', families=len(rows), maximum_dense_log_delta=maximum, checks=rows)
(base / 'verification.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
