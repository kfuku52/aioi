"""Conditional parametric sequence bootstrap to calibrate explicit eta shrinkage.

G, mapping and branch lengths are fixed to fitted eta-zero DTL anchor trees.
This is not a full branching-process bootstrap or a universal alpha guarantee.
No heldout RF or likelihood is used to choose lambda.
"""
import json
import shutil
from pathlib import Path

import numpy as np

from dtlx_generate import dump, jc_sequences, nested
from dtlx_improved_run import execute
from trees import nj_start, parse, summary

base = Path('benchmarks/results/dtlx-improved-calibration').resolve()
base.mkdir(parents=True, exist_ok=True)
anchors_base = Path('benchmarks/results/dtlx-development-v2')
anchors = ['x1-00-s8-eta0-n500-NJ', 'x1-01-s8-eta0-n500-NJ',
           'x1-02-s8-eta0-n500-NJ', 'msc-N0.05-00-etaNone-n500-NJ']
seed = 20261077
lambdas = [0, 4, 16, 64]
policy = dict(seed=seed, bootstrap='JC sequences conditional on four fitted eta-zero DTL trees',
              anchors=anchors, draws_per_anchor=5, sites=[100, 100, 500, 100, 500],
              candidates=lambdas, target_positive_eta_fraction=.05, eta_threshold=1e-4,
              criterion='smallest predeclared lambda with <=1/20 positive eta results and all runs successful',
              no_holdout_use=True, limitation='conditional-on-tree calibration, four anchor families; '
              'no unconditional or universal false-positive guarantee')
if not (base / 'datasets.json').exists():
    dump(base / 'calibration-protocol.json', policy)
    records = json.loads((anchors_base / 'results.json').read_text())
    datasets = {d['id']: d for d in json.loads((anchors_base / 'datasets.json').read_text())}
    rows = []
    for a, key in enumerate(anchors):
        source = datasets[key]
        fitted = next(r for r in records if r['dataset'] == key and r['method'] == 'DTL')
        for draw, sites in enumerate(policy['sites']):
            ident = f'bootstrap-a{a}-b{draw}-n{sites}'
            folder = base / 'data' / ident
            folder.mkdir(parents=True)
            for name in ['species.nwk', 'mapping.tsv']:
                shutil.copyfile(Path(source['directory']) / name, folder / name)
            text = Path(fitted['tree_path']).read_text()
            truth = folder / 'G.nwk'; truth.write_text(text)
            sequences = jc_sequences(nested(text), sites, np.random.default_rng(seed + a * 1000 + draw))
            alignment = folder / 'alignment.fasta'
            alignment.write_text(''.join(f'>{gene}\n{dna}\n' for gene, dna in sorted(sequences.items())))
            initial = folder / 'initial.nwk'
            initial.write_text(nj_start(sequences, seed + draw))
            rows.append(dict(id=ident, family=key.split('-eta')[0], suite='conditional-bootstrap',
                             condition=f'anchor{a}:n{sites}', sites=sites, start='NJ', eta_true=0,
                             species=source['species'], genes=len(sequences), directory=str(folder),
                             truth=str(truth), alignment=str(alignment), initial=str(initial),
                             fitted_null_parameters=fitted['estimated_model']['dtl_parameters']))
    dump(base / 'datasets.json', rows)
    import hashlib
    dump(base / 'input-sha256.json', {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
                                    for p in base.rglob('*') if p.is_file()})
else:
    assert json.loads((base / 'calibration-protocol.json').read_text()) == policy

exe = str(Path('install-dtlx-improved/bin/aioi').resolve())
configurations = {f'lambda{value}': dict(executable=exe, model='DTLX', penalty=value,
                                      arguments=['--x-penalty', str(value), '--root-support', 'off'])
                  for value in lambdas}
configurations['DTL'] = dict(executable=exe, model='DTL', arguments=['--root-support', 'off'])
dump(base / 'methods.json', configurations)
rows = execute(base, configurations)
summaries = []
for value in lambdas:
    selected = [r for r in rows if r['method'] == f'lambda{value}']
    positive = sum(r.get('estimated_model', {}).get('eta', 0) > policy['eta_threshold'] for r in selected)
    summaries.append(dict(penalty=value, successful=sum(r['status'] == 'success' for r in selected),
                          draws=len(selected), positive_eta=positive,
                          mean_RF=sum(r['metrics']['unrooted_rf_normalized'] for r in selected if 'metrics' in r) /
                          sum('metrics' in r for r in selected),
                          qualifies=len(selected) == 20 and positive <= 1 and all(r['status'] == 'success' for r in selected)))
qualified = [r['penalty'] for r in summaries if r['qualifies']]
assert qualified, 'No predeclared penalty meets conditional bootstrap target; do not improvise on heldout.'
dump(base / 'selection.json', dict(policy=policy, summaries=summaries, selected_penalty=min(qualified),
                                  accuracy_used_for_selection=False,
                                  interpretation='explicit experimental regularization calibrated on conditional null draws'))
print(json.dumps(json.loads((base / 'selection.json').read_text()), indent=2))
