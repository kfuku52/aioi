"""Re-simulate alignments on sealed, truth-labelled histories."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.linalg import expm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'docs/validation/nonreversible-roots-20261120'
sys.path.insert(0, str(HERE.parent / 'generax'))
from dtlx_generate import nested
from trees import nj_start

CONDS = ('reversible', 'circulation', 'gc_shift')

def simulate(case, condition, sign):
    tree = nested(case['true_tree'])
    rng = np.random.default_rng(case['seed'] + 370101)
    root = rng.integers(4, size=1000)
    sequences = {}
    def descend(node, parent, gc):
        pi = np.array([1-gc, gc, gc, 1-gc]) / 2
        q = np.tile(pi, (4, 1))
        np.fill_diagonal(q, 0)
        q -= np.diag(q.sum(axis=1))
        q /= -pi @ q.diagonal()
        if condition == 'circulation':
            for i in range(4):
                j = (i + 1) % 4
                q[i,j] += sign * .7 / 3
                q[j,i] -= sign * .7 / 3
        matrix = expm(q * node['length'])
        assert np.allclose(matrix.sum(axis=1), 1)
        cumulative = matrix.cumsum(axis=1)
        child = (rng.random(len(parent))[:,None] > cumulative[parent,:3]).sum(axis=1)
        if not node['children']:
            sequences[node['label']] = ''.join(np.array(list('ACGT'))[child])
        for v in node['children']:
            descend(v, child, gc)
    for side, n in enumerate(tree['children']):
        descend(n, root, (.75 if side == 0 else .25) if condition == 'gc_shift' else .5)
    return dict(family=case['family'], truth_root=case['true_tree'], truth_T2=case['truth']['T2'],
                regime=case['regime'], generator=case['generator'], condition=condition,
                species=case['species'], mapping=case['mapping'], seed=case['seed']+370101,
                fasta=''.join(f'>{g}\n{s}\n' for g,s in sorted(sequences.items())),
                initial=nj_start(sequences, case['seed']+371101))

if __name__ == '__main__':
    src = ROOT/'docs/validation/native-event-support-20261120/inputs.jsonl.gz'
    assert hashlib.sha256(src.read_bytes()).hexdigest() == 'ecc9b597034419907fbb46998b66614e60197444339058a5269e0e1f313b6642'
    archive = OUT/'inputs.jsonl.gz'
    if archive.exists():
        raise FileExistsError(archive)
    seen = Counter()
    with gzip.open(src, 'rt') as inp, gzip.open(archive.with_suffix('.pending'), 'wt') as out:
        for line in inp:
            c = json.loads(line)
            cell = c['regime'], c['generator']
            i = seen[cell]
            seen[cell] += 1
            if i < 27:
                out.write(json.dumps(simulate(c, CONDS[i%3], 1 if (i//3)%2 else -1))+'\n')
    assert len(seen) == 12 and set(seen.values()) == {50}
    archive.with_suffix('.pending').rename(archive)
