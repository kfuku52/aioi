"""Known posthoc regressions, excluded from fresh performance claims."""
import json
from pathlib import Path

from dtlx_generate import dump
from dtlx_improved_run import run

base = Path('benchmarks/results/dtlx-improved-regressions').resolve()
base.mkdir(exist_ok=True)
data = {d['id']: d for d in json.loads(Path('benchmarks/results/dtlx-heldout/datasets.json').read_text())}
keys = ['x1-06-s8-eta0.05-n100-NJ', 'x1-06-s8-eta0.2-n100-NJ',
        'x1-01-s16-eta0.05-n100-random', 'x1-01-s16-eta0.05-n500-random']
exe = str(Path('install-dtlx-improved/bin/aioi').resolve())
penalty = json.loads(Path('benchmarks/results/dtlx-improved-calibration/selection.json').read_text())['selected_penalty']
configs = {
    'DTL': dict(executable=exe, model='DTL', arguments=['--root-support', 'off']),
    'X': dict(executable=exe, model='DTLX', arguments=['--root-support', 'off']),
    'X_without_root_profile': dict(executable=exe, model='DTLX', arguments=['--root-support', 'off', '--root-eta-profile', 'off']),
    'X_penalty': dict(executable=exe, model='DTLX', penalty=penalty, arguments=['--root-support', 'off', '--x-penalty', str(penalty)]),
}
dump(base / 'protocol.json', dict(posthoc=True, new_heldout=False, keys=keys, configurations=configs))
rows = []
for key in keys:
    for method, configuration in configs.items():
        rows.append(run(data[key], method, configuration, base))
        dump(base / 'results.json', rows)
print(json.dumps(dict(runs=len(rows))))
