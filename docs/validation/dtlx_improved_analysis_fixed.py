"""Prespecified paired family summaries; failures and partial runs stay visible."""
import json
import math
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from dtlx_generate import dump

base = Path('benchmarks/results/dtlx-improved-heldout')
rows = json.loads((base / 'results.json').read_text())
data = json.loads((base / 'datasets.json').read_text())
indexed = {(r['dataset'], r['method']): r for r in rows}
methods = list(json.loads((base / 'methods.json').read_text()))


def interval(pairs):
    grouped = {}
    for family, difference in pairs:
        grouped.setdefault(family, []).append(difference)
    means = np.array([np.mean(values) for values in grouped.values()])
    rng = np.random.default_rng(20261089)
    draws = means[rng.integers(len(means), size=(10000, len(means)))].mean(axis=1)
    return [float(v) for v in np.quantile(draws, [.025, .975])]


strata = [('X1 eta0', lambda d: d['suite'] == 'X1' and d['eta_true'] == 0),
          ('X1 positive eta', lambda d: d['suite'] == 'X1' and d['eta_true'] > 0),
          ('MSC', lambda d: d['suite'] == 'MSC'),
          ('MLMSC-II', lambda d: d['suite'] == 'MLMSC-II')]
strata += [(f'X1 {sites} sites', lambda d, sites=sites: d['suite'] == 'X1' and d['sites'] == sites)
           for sites in [100, 500]]
strata += [(s, lambda d, s=s: d['stratum'] == s) for s in sorted({d['stratum'] for d in data})]
summaries = []
for name, predicate in strata:
    inputs = [d for d in data if predicate(d)]
    if not inputs:
        continue
    for method in methods:
        selected = [indexed[(d['id'], method)] for d in inputs]
        paired = [(d, indexed[(d['id'], 'DTL')], indexed[(d['id'], method)]) for d in inputs
                  if indexed[(d['id'], 'DTL')]['status'] == 'success' and indexed[(d['id'], method)]['status'] == 'success']
        emitted = [r for r in selected if 'metrics' in r]
        r = dict(stratum=name, method=method, inputs=len(inputs), independent_families=len({d['family'] for d in inputs}),
                 statuses=dict(Counter(r['status'] for r in selected)), emitted_trees=len(emitted),
                 all_emitted_mean_RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in emitted])) if emitted else None,
                 complete_pairs=len(paired), complete_pair_families=len({d['family'] for d, _, _ in paired}))
        if paired:
            delta = [(d['family'], b['metrics']['unrooted_rf_normalized'] - a['metrics']['unrooted_rf_normalized'])
                     for d, a, b in paired]
            r.update(DTL_RF=float(np.mean([a['metrics']['unrooted_rf_normalized'] for _, a, _ in paired])),
                     method_RF=float(np.mean([b['metrics']['unrooted_rf_normalized'] for _, _, b in paired])),
                     RF_delta=float(np.mean([v for _, v in delta])), family_bootstrap_interval=interval(delta),
                     wins=sum(v < -1e-9 for _, v in delta), ties=sum(abs(v) <= 1e-9 for _, v in delta),
                     losses=sum(v > 1e-9 for _, v in delta),
                     median_wall_ratio=float(np.median([b['wall_seconds'] / a['wall_seconds'] for _, a, b in paired])),
                     eta_zero=None if method == 'DTL' else sum(b['estimated_model']['eta'] <= 1e-5 for _, _, b in paired))
        summaries.append(r)
comparisons = []
for method in ['X', 'X_penalty']:
    pairs = [(d, indexed[(d['id'], 'X_before')], indexed[(d['id'], method)]) for d in data
             if indexed[(d['id'], 'X_before')]['status'] == 'success' and indexed[(d['id'], method)]['status'] == 'success']
    comparisons.append(dict(method=method, pairs=len(pairs),
                            objective_gain_kind='raw summed likelihood; penalized criteria are not equated with ML',
                            higher_raw_likelihood=sum(b['scores']['log_sequence'] + b['scores']['log_reconciliation'] >
                                                      a['scores']['objective_value'] + 1e-6 for _, a, b in pairs),
                            lower_raw_likelihood=sum(b['scores']['log_sequence'] + b['scores']['log_reconciliation'] <
                                                     a['scores']['objective_value'] - 1e-6 for _, a, b in pairs)))
dump(base / 'analysis.json', dict(statuses=dict(Counter(r['status'] for r in rows)), summaries=summaries,
                                 comparisons_to_previous=comparisons, family_resamples=10000,
                                 inference='Exploratory strata; no multiple-testing or universal superiority claim',
                                 failure_policy='Missing trees have no imputed RF; complete-pair and all-emitted denominators reported'))

main = [r for r in summaries if r['stratum'] in ['X1 eta0', 'X1 positive eta', 'MSC', 'MLMSC-II']]
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6))
conditions = list(dict.fromkeys(r['stratum'] for r in main))
colors = ['#63748b', '#aa7848', '#346b9a', '#65935d']
for j, method in enumerate(methods):
    selected = [next(r for r in main if r['stratum'] == name and r['method'] == method) for name in conditions]
    y = [r.get('method_RF', float('nan')) for r in selected]
    positions = np.arange(len(conditions)) + (j - 1.5) * .19
    axes[0].bar(positions, y, width=.18, label=method, color=colors[j])
    if method != 'DTL':
        axes[1].bar(positions, [r.get('median_wall_ratio', float('nan')) for r in selected], width=.18, color=colors[j])
for ax in axes:
    ax.set_xticks(np.arange(len(conditions)), conditions, rotation=16, ha='right')
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
axes[0].set_ylabel('Mean normalized unrooted RF (smaller is better)')
axes[0].set_title('Complete-pair accuracy; all failures retained in tables')
axes[0].legend(frameon=False, fontsize=9)
axes[1].axhline(1, color='#777777', ls=':', lw=1)
axes[1].set_ylabel('Median serial wall time / DTL')
axes[1].set_title('Same CPU, threads, inputs and search caps')
fig.tight_layout()
for suffix in ['png', 'pdf']:
    fig.savefig(Path('docs/figures') / f'dtlx-improved-converged.{suffix}', dpi=190)
plt.close(fig)
for r in main:
    print(json.dumps(r))
