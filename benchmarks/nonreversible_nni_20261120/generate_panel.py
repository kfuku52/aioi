"""Generate the prospectively sealed, independent NNI panel."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import json
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'docs/validation/nonreversible-nni-20261120'
sys.path.insert(0, str(HERE.parent / 'circulation_default_20261120'))
from panel import CONDS, ROOT, nj_start, simulate, standard


def generate(item):
    g, r, i = item
    design = json.loads((HERE.parent / 'generax/rf_power_design_20261027.json').read_text())
    design['seeds']['master'] = 1680000000
    src = standard(design, g, r, i)
    cond = CONDS[i % 4]
    case = simulate(src, 'circulation' if cond == 'off_axis' else cond, 1 if (i // 4) % 2 else -1)
    if cond == 'off_axis':
        lines = case['fasta'].splitlines()
        seq = {h[1:]: s.translate(str.maketrans('GT', 'TG')) for h, s in zip(lines[::2], lines[1::2])}
        case['fasta'] = ''.join(f'>{name}\n{s}\n' for name, s in seq.items())
        case['initial'] = nj_start(seq, src['seed'] + 371101)
    case.update(condition=cond, family='nni037-' + case['family'], history_seed=src['seed'])
    return case


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as pool:
        cases = list(pool.map(generate, [(g, r, i) for g in range(2) for r in range(6) for i in range(36)]))
    for field in ['species', 'history_seed', 'family']:
        assert len({c[field] for c in cases}) == 432
    for study, field in [('circulation-default-20261120','history_seed'), ('native-event-support-20261120','seed')]:
        with gzip.open(ROOT / 'docs/validation' / study / 'inputs.jsonl.gz', 'rt') as f:
            old = list(map(json.loads, f))
        assert not {c['species'] for c in cases}.intersection(c['species'] for c in old)
        assert not {c['history_seed'] for c in cases}.intersection(c[field] for c in old)
    with gzip.open(OUT / 'inputs.jsonl.gz', 'xt') as f:
        for c in cases:
            f.write(json.dumps(c, separators=(',', ':')) + '\n')
