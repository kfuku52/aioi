"""Verify fixed-tree numerical equivalence independently of full-search timings."""
import gzip
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay_search import PRIOR_OUT, digest, prepare, records
from common import fair


def run(before, after, output):
    def compare(index_case):
        i, case = index_case
        model = ('GY94' if i % 2 == 0 else 'MG94') + '+F3X4' + ('+G4', '+R4', '+R4+I')[i % 3]
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory)
            inputs = prepare(d, case, 'codon', 'DTLX')
            args = ['evaluate', '--alignment', d/'seq', '--gene-tree', d/'nj', '--species-tree', d/'st',
                    '--mapping', d/'map', '--dtl-parameters', d/'dtl', '--datatype', 'codon', '--model', model,
                    '--parameter-mode', 'fixed', '--reconciliation', 'DTLX', '--x-rate', 'fixed:0.2',
                    '--root-support', 'off', '--event-support', 'off', '--support-draws', '0',
                    '--traceback-mode', 'viterbi_derivation', '--threads', '1', '--seed', '0']
            if '+R4' in model:
                args.extend(['--free-rate-rates', '0.25,0.5,1.25,2', '--free-rate-weights', '0.25,0.25,0.25,0.25'])
            else:
                args.extend(['--gamma-shape', '0.7'])
            if '+I' in model:
                args.extend(['--invariant-fraction', '0.2'])
            hashes = []
            for binary in (before, after):
                result = subprocess.run([binary, *args], cwd=d, env=fair.ENV, timeout=180,
                                        capture_output=True, text=True, check=True)
                doc = json.loads(result.stdout)
                assert doc['status'] == 'success'
                fields = {k: doc[k] for k in ('scores', 'substitution_Q', 'model', 'outputs', 'reconciliation_state_sha256')}
                hashes.append(digest(json.dumps(fields, sort_keys=True).encode()))
            assert hashes[0] == hashes[1], case['family']
            return dict(family=case['family'], model=model, inputs=inputs, science=hashes[0])

    cases = list(records(PRIOR_OUT/'inputs.jsonl.gz'))
    assert len({c['family'] for c in cases}) == len(cases) == 120
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(compare, enumerate(cases)))
    with gzip.open(output, 'wt') as stream:
        json.dump(rows, stream)
    print('Verified', len(rows), 'paired fixed-tree evaluations')


if __name__ == '__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
