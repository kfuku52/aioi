"""Accuracy of best-so-far trees under equal caps, including partial outputs.

The frozen analysis also reports converged complete pairs. This supplement
retains every emitted tree and bootstraps whole family clusters with their
actual pair counts, so missingness cannot change the point/interval estimand.
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np

base = Path('benchmarks/results/dtlx-improved-heldout')
rows = json.loads((base / 'results.json').read_text())
data = json.loads((base / 'datasets.json').read_text())
indexed = {(r['dataset'], r['method']): r for r in rows}
strata = [('X1 eta0', lambda d: d['suite'] == 'X1' and d['eta_true'] == 0),
          ('X1 positive eta', lambda d: d['suite'] == 'X1' and d['eta_true'] > 0),
          ('MSC', lambda d: d['suite'] == 'MSC'), ('MLMSC-II', lambda d: d['suite'] == 'MLMSC-II')]
strata += [(f'{suite} n{sites}', lambda d, suite=suite, sites=sites: d['suite'] == suite and d['sites'] == sites)
           for suite in ['X1', 'MSC', 'MLMSC-II'] for sites in [100, 500]]
summaries = []
for name, predicate in strata:
    inputs = [d for d in data if predicate(d)]
    for method in ['X_before', 'X', 'X_penalty']:
        pairs = [(d, indexed[(d['id'], 'DTL')], indexed[(d['id'], method)]) for d in inputs
                 if 'metrics' in indexed[(d['id'], 'DTL')] and 'metrics' in indexed[(d['id'], method)]]
        grouped = {}
        differences = []
        for d, a, b in pairs:
            delta = b['metrics']['unrooted_rf_normalized'] - a['metrics']['unrooted_rf_normalized']
            grouped.setdefault(d['family'], []).append(delta)
            differences.append(delta)
        result = dict(stratum=name, method=method, intended_pairs=len(inputs), emitted_pairs=len(pairs),
                      statuses=dict(Counter(indexed[(d['id'], method)]['status'] for d in inputs)))
        if pairs:
            count = np.array([len(v) for v in grouped.values()]); sums = np.array([sum(v) for v in grouped.values()])
            rng = np.random.default_rng(20261097)
            samples = rng.integers(len(count), size=(10000, len(count)))
            means = sums[samples].sum(axis=1) / count[samples].sum(axis=1)
            result.update(families=len(grouped), DTL_RF=float(np.mean([a['metrics']['unrooted_rf_normalized'] for _, a, _ in pairs])),
                          method_RF=float(np.mean([b['metrics']['unrooted_rf_normalized'] for _, _, b in pairs])),
                          RF_delta=float(np.mean(differences)), family_interval=[float(v) for v in np.quantile(means, [.025, .975])],
                          wins=sum(v < -1e-9 for v in differences), ties=sum(abs(v) <= 1e-9 for v in differences),
                          losses=sum(v > 1e-9 for v in differences),
                          median_wall_ratio=float(np.median([b['wall_seconds'] / a['wall_seconds'] for _, a, b in pairs])))
        summaries.append(result)
output = dict(kind='all emitted best-so-far pairs under fixed budgets, including native exit6', summaries=summaries,
              distinction='Convergence-only statistics remain in analysis.json; neither imputes missing trees.',
              confidence='Exploratory paired cluster bootstrap, 10000 draws; not parameter or tree-support intervals')
(base / 'budget-analysis.json').write_text(json.dumps(output, indent=2) + '\n')
for row in summaries[:12]:
    print(json.dumps(row))

# The same full input sets have trees from every method. Plot this shared
# denominator, rather than comparing differently filtered converged means.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

conditions = ['X1 eta0', 'X1 positive eta', 'MSC', 'MLMSC-II']
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6))
methods = ['DTL', 'X_before', 'X', 'X_penalty']
colors = ['#63748b', '#aa7848', '#346b9a', '#65935d']
for j, method in enumerate(methods):
    selected = [next(r for r in summaries if r['stratum'] == name and r['method'] == ('X' if method == 'DTL' else method))
                for name in conditions]
    assert all(r['emitted_pairs'] == r['intended_pairs'] for r in selected)
    positions = np.arange(4) + (j - 1.5) * .19
    axes[0].bar(positions, [r['DTL_RF' if method == 'DTL' else 'method_RF'] for r in selected],
                width=.18, color=colors[j], label=method)
    if method != 'DTL':
        axes[1].bar(positions, [r['median_wall_ratio'] for r in selected], width=.18, color=colors[j])
for ax in axes:
    ax.set_xticks(np.arange(4), conditions, rotation=16, ha='right')
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
axes[0].set_ylabel('Mean normalized unrooted RF (smaller is better)')
axes[0].set_title('All emitted best-so-far trees; same input sets')
axes[0].legend(frameon=False, fontsize=9)
axes[1].axhline(1, color='#777777', ls=':', lw=1)
axes[1].set_ylabel('Median serial wall time / DTL')
axes[1].set_title('Same CPU, threads, inputs and search caps')
fig.tight_layout()
for suffix in ['png', 'pdf']:
    fig.savefig(Path('docs/figures') / f'dtlx-improved.{suffix}', dpi=190)
plt.close(fig)
