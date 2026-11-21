"""Independent input translation, likelihood, inventory, and file integrity checks."""
import hashlib
import json
import math
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from search import (COMPOSITION, KAPPA, METHODS, MODELS, OMEGA, OUT, HERE, TYPES, WORK_RATES,
                    WORK_WEIGHTS, csv, encode_views, fair, records, rowkey, sha)
from models import CODONS, DECODE

STANDARD = dict(zip(map(''.join, product('TCAG', repeat=3)),
                    'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'))
assert len(STANDARD) == 64 and set(CODONS) == {k for k, a in STANDARD.items() if a != '*'}


def as_dict(fasta):
    return {v.splitlines()[0]: ''.join(v.splitlines()[1:]) for v in fasta.split('>') if v}


def inputs(cases):
    ntips = 0
    for c in cases:
        v, _ = encode_views(c)
        aa, enc = as_dict(v['aa']), as_dict(v['multistate'])
        assert v['dna'] == v['codon'] == c['cds']
        for tip, seq in as_dict(c['cds']).items():
            assert seq == ''.join(DECODE[b] for b in enc[tip])
            assert ''.join(STANDARD[seq[i:i+3]] for i in range(0, 900, 3)) == aa[tip]
            ntips += 1
        assert {k: hashlib.sha256(s.encode()).hexdigest() for k, s in v.items()} == c['view_sha']
    assert len(set(c['seed'] for c in cases)) == len(cases) == 120
    assert set(Counter((c['generator'], c['regime']) for c in cases).values()) == {10}
    return {'independent_families': len(cases), 'unique_tips_within_families': ntips,
            'translated_and_decoded_codon_cells': ntips * 300}


def source_check():
    protocol = json.loads((OUT / 'protocol.json').read_text())
    receipt = json.loads((OUT / 'receipt.json').read_text())
    ext = json.loads((OUT / 'extension_receipt.json').read_text())
    assert receipt['protocol'] == ext['protocol'] == sha(OUT / 'protocol.json')
    assert ext['original'] == receipt['results'] == sha(OUT / 'results.jsonl.gz')
    assert ext['results'] == sha(OUT / 'extension.jsonl.gz')
    assert ext['extension_design'] == sha(HERE / 'extension.md') and ext['runner'] == sha(HERE / 'extend.py')
    assert protocol['inputs'] == sha(OUT / 'inputs.jsonl.gz') and protocol['design'] == sha(HERE / 'design.md')
    assert all(sha(HERE / n) == h for n, h in protocol['scripts'].items())
    for e in protocol['engines'].values():
        assert fair.engine(Path(e['path'])) == e
    return protocol


def fixed_tree(task):
    binary, c, r = task
    dt = r['type']
    model = r.get('calibration', {})
    gene = float(r['stats'].split()[0])
    with tempfile.TemporaryDirectory(prefix='aioi-seq-check-') as s:
        d = Path(s)
        views, _ = encode_views(c)
        for k, v in [('seq', views[dt]), ('tree', r['returned_tree']), ('st', c['species']),
                     ('map', 'gene\tspecies\n' + ''.join(f'{g}\t{a}\n' for g, a in sorted(c['mapping'].items())))]:
            (d / k).write_text(v)
        args = [binary, 'evaluate', '--alignment', d/'seq', '--gene-tree', d/'tree',
                '--species-tree', d/'st', '--mapping', d/'map', '--datatype', dt, '--model', MODELS[dt],
                '--reconciliation', 'none', '--parameter-mode', 'fixed', '--root-support', 'off',
                '--free-rate-rates', csv(model.get('category_rates', WORK_RATES)),
                '--free-rate-weights', csv(model.get('category_weights', WORK_WEIGHTS))]
        if dt == 'codon':
            args += ['--kappa', str(model.get('kappa', KAPPA)), '--omega', str(model.get('omega', OMEGA)),
                     '--codon-frequencies', csv(model.get('codon_composition', COMPOSITION))]
        proc = subprocess.run(args, env=fair.ENV, cwd=d, capture_output=True, text=True, check=True, timeout=120)
        native = json.loads(proc.stdout)['scores']['log_sequence']
    # GeneRax stats and exported edge lengths both round their full-precision values.
    half_unit = 0.5 * 10**(math.floor(math.log10(abs(gene))) - 5)
    delta = abs(native - gene)
    return dict(family=c['family'], type=dt, mode=r['mode'], method=r['method'],
                native=native, generax=gene, abs_delta=delta, limit=half_unit + 0.005, ok=delta <= half_unit + 0.005)


def main():
    protocol = source_check()
    cases = records(OUT / 'inputs.jsonl.gz')
    report = inputs(cases)
    by_id = {c['family']: c for c in cases}
    rows = records(OUT / 'results.jsonl.gz') + records(OUT / 'extension.jsonl.gz')
    assert len(rows) == 4320 and {rowkey(r) for r in rows} == {
        (f, t, m, mode) for f in by_id for t in TYPES for m in METHODS for mode in ('controlled', 'ml')}
    controls = [r for r in rows if r['mode'] == 'controlled' and r['status'] == 'success']
    for r in controls:
        rec = r['method'].split('_')[1]
        if r['method'].startswith('GeneRax'):
            rates = [float(x) for x in r['stats'].partition('Reconciliation rates =')[2].split()]
            assert rates == ([.1,.2,.1] if 'T' in rec else [.1,.2])
        else:
            m = r['model']
            assert m['parameter_mode'] == 'fixed'
            assert (m['category_rates'],m['category_weights']) == (WORK_RATES,WORK_WEIGHTS)
            rates = m['dtl_parameters']
            assert (rates['duplication'],rates['loss'],rates['transfer']) == (.1,.2,.1 if 'T' in rec else 0.)
            assert m['eta'] == (.2 if 'X' in rec else None)
            if r['type'] == 'codon':
                assert (m['kappa'],m['omega'],m['codon_composition']) == (KAPPA,OMEGA,COMPOSITION)
    report['fixed_parameter_inventories_verified'] = len(controls)
    tasks = [(protocol['engines']['aioi']['path'], by_id[r['family']], r) for r in rows
             if r['status'] == 'success' and r['method'].startswith('GeneRax')
             and (r['mode'] == 'controlled' or r['type'] == 'codon')]
    with ThreadPoolExecutor(8) as pool:
        checks = list(pool.map(fixed_tree, tasks))
    groups = {}
    for r in checks:
        groups.setdefault(r['mode'] + '_' + r['type'], []).append(r)
    report['sequence_likelihood_checks'] = {k: dict(n=len(g), max_absolute_difference=max(x['abs_delta'] for x in g),
        outside_tolerance=sum(not x['ok'] for x in g)) for k, g in groups.items()}
    report['exceptions'] = [x for x in checks if not x['ok']]
    report['verified_unique_inventory'] = len(rows)
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n')
    if report['exceptions']:
        raise ValueError('Exported GeneRax tree likelihood discrepancy; see verification.json')


if __name__ == '__main__':
    main()
