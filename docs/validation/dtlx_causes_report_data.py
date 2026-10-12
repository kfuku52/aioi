"""Summarize saved posthoc diagnostics and render scientific figures."""
import json
import math
import statistics
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

out = Path('benchmarks/results/dtlx-cause-diagnostics')
read = lambda name: json.loads((out / name).read_text())
inventory = read('inventory.json')
rankings = read('six-rankings.json')
slices = read('eta-slices.json')
roots = read('root-weights.json')
summary = dict(
    scope='Posthoc cause diagnosis of frozen results; not an independent superiority test.',
    paired_T_transitions=inventory['paired_T_transitions'],
    original_accuracy_losses=[r for r in inventory['changes'] if r['RF_delta'] > 0],
    baseline_ceiling=inventory['baseline_ceiling'],
    six_tip_profiles=[dict(alignment=r['alignment'], model=r['model'],
                          RF=r['winner_metrics']['unrooted_rf_normalized'],
                          gap_over_best_true_unrooted=r['winning_minus_best_true_unrooted'],
                          estimated_eta=r['winner']['parameters']['eta'])
                      for r in rankings if r['sites'] == 100 or r['model'] == 'X_ml'],
    eta_slice_summary={},
    root_conditional_summary=[],
    branch_refit_maximum_gain=max(r['gain'] for r in read('sequence-fit-gaps.json')),
    factorization_maximum_delta=max(abs(r['factorization_delta']) for r in read('factorization.json')),
    root_eta_joint_gain=math.log(27 / 8),
    MSC_X_only_template_unreachable=sum(not r['unrooted_truth_reachable'] for r in read('coverage.json')['MSC_template_coverage']),
    verification=read('verification.json'),
    selected_verification_maximum_delta=read('selected-verification.json')['maximum_selected_reconciliation_delta'],
    candidate_cross_profiles={},
)
for tag in ['large', 'gain', 'joint']:
    rows = [json.loads(s) for s in (out / f'{tag}-scan.jsonl').read_text().splitlines()]
    profiles = []
    for row in rows:
        for model in ['DTL_ml', 'X_ml']:
            p = max((r['profiles'][model] for r in row['roots']),
                    key=lambda p: p['log_reconciliation'] if p['log_reconciliation'] is not None else -math.inf)
            seq = row['sequences'][0]['log_sequence']
            profiles.append(dict(candidate=row['id'], model=model, parameters=p,
                                 sequence=seq, reconciliation=p['log_reconciliation'],
                                 objective=seq + p['log_reconciliation']))
    summary['candidate_cross_profiles'][tag] = profiles
supplement = json.loads(Path('benchmarks/results/dtlx-mlmsc2-heldout/results.json').read_text())
summary['original_joint_accuracy_losses'] = []
for x in (r for r in supplement if r['method'] == 'DTLX'):
    dtl = next(r for r in supplement if r['method'] == 'DTL' and r['dataset'] == x['dataset'])
    if x['metrics']['unrooted_rf_normalized'] > dtl['metrics']['unrooted_rf_normalized']:
        summary['original_joint_accuracy_losses'].append(dict(
            dataset=x['dataset'], eta=x['estimated_model']['eta'],
            DTL_parameters=dtl['estimated_model']['dtl_parameters'],
            X_parameters=x['estimated_model']['dtl_parameters'],
            score_delta={k: x['scores'][k] - dtl['scores'][k] for k in ['log_sequence', 'log_reconciliation', 'objective_value']},
        ))
for suite in ['X1', 'MSC']:
    rows = [r for r in slices if r['suite'] == suite]
    summary['eta_slice_summary'][suite] = dict(
        inputs=len(rows), negative_right_slopes=sum(r['right_slope_fixed_DTL_parameters'] < 0 for r in rows),
        no_grid_gain_over_1e_minus_6=sum(r['grid_gain'] <= 1e-6 for r in rows),
        tolerance=1e-6, kind='fixed DTL output topology and parameters; finite right slope at eta=0 using 1e-4',
    )
for eta in [0, .05, .2, .5]:
    rows = [r for r in roots if r['eta'] == eta]
    summary['root_conditional_summary'].append(dict(
        eta=eta, families=len(rows), known_parameter_MAP_correct=sum(r['known_parameter_MAP_root_correct'] for r in rows),
        mean_true_root_weight=statistics.mean(r['true_root_weight'] for r in rows),
        mean_normalized_entropy=statistics.mean(r['normalized_entropy'] for r in rows),
        sequence_reroot_maximum_spread=max(r['sequence_reroot_spread'] for r in rows),
    ))
(out / 'diagnosis-summary.json').write_text(json.dumps(summary, indent=2) + '\n')

plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42})
fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.1))
colors = ['#3268a8', '#db8740', '#799c57']
etas = [.05, .2, .5]
losses = [next(r for r in inventory['changes'] if r['dataset'] == f'x1-06-s8-eta{eta}-n100-NJ') for eta in etas]
ax = axes[0, 0]
position = np.arange(3)
for j, (key, label) in enumerate([('log_sequence', 'Sequence'), ('log_reconciliation', 'Reconciliation')]):
    values = [r['score_delta'][key] for r in losses]
    ax.bar(position + (j - .5) * .32, values, .30, color=colors[j], label=label)
    for x, y in zip(position + (j - .5) * .32, values):
        ax.text(x, y + (.08 if y > 0 else -.08), f'{y:+.2f}', ha='center', va='bottom' if y > 0 else 'top', fontsize=9)
ax.axhline(0, color='#555555', lw=.8)
ax.set_xticks(position, [f'eta={eta}' for eta in etas])
ax.set_ylim(-.9, 5.1)
ax.set_ylabel('DTLX minus DTL log likelihood')
ax.set_title('A  Small DNA penalty, larger reconciliation gain', loc='left', fontsize=11)
ax.legend(frameon=False, loc='upper right')
ax.text(.03, .94, 'One six-tip family, 100 sites\nOriginal returned trees: RF 0 -> 1/3', transform=ax.transAxes, va='top', fontsize=9)

ax = axes[0, 1]
eta = np.linspace(0, 1, 401)
ax.plot(eta, eta * (1 - eta) ** 2 / 2, color=colors[0], label='Original root: eta(1-eta)^2/2')
ax.plot(eta, eta ** 2 / 4, color=colors[1], label='Alternative root: eta^2/4')
ax.scatter([1/3, 1/3, 1], [2/27, 1/36, 1/4], color=[colors[0], colors[1], colors[1]], zorder=5)
ax.axvline(1/3, color='#888888', ls=':', lw=1)
ax.set_xlim(0, 1.04); ax.set_ylim(0, .28)
ax.set_xlabel('eta'); ax.set_ylabel('Exact X1 channel probability')
ax.set_title('B  Root and eta must move together', loc='left', fontsize=11)
ax.legend(frameon=False, loc='upper left', fontsize=9)
ax.text(.04, .50, 'Joint gain: log(27/8) = 1.216\nBoth solutions retain the wrong unrooted tree', transform=ax.transAxes, fontsize=9)

ax = axes[1, 0]
for j, (model, label) in enumerate([('X_ml', 'Estimated D/T/L/eta'), ('oracle', 'Generating D/T/L/eta')]):
    values = []
    for e in [0, .05, .2, .5]:
        rows = [r for r in rankings if r['eta_true'] == e and r['sites'] == 100]
        r = next(r for r in rows if r['model'] == model) if model != 'oracle' else next(r for r in rows if r['model'].startswith('known_rates_eta_'))
        values.append(r['winning_minus_best_true_unrooted'])
    xs = np.arange(4) + (j - .5) * .32
    ax.bar(xs, values, .30, label=label, color=colors[j])
ax.set_xticks(np.arange(4), ['0', '0.05', '0.2', '0.5']); ax.set_xlabel('Generating eta')
ax.set_ylabel('Best score minus best true-topology score')
ax.set_title('C  Known rates do not remove short-DNA errors', loc='left', fontsize=11)
ax.legend(frameon=False, fontsize=9)
ax.text(.03, .93, '105 unrooted topologies, 9 roots each\n100 sites; continuous fits are local', transform=ax.transAxes, fontsize=9, va='top')
ax.set_ylim(0, 5.6)

ax = axes[1, 1]
for i, e in enumerate([0, .05, .2, .5]):
    rows = [r for r in roots if r['eta'] == e]
    y = [r['true_root_weight'] for r in rows]
    x = i + np.linspace(-.13, .13, len(y))
    ax.scatter(x, y, color=colors[0], s=24, alpha=.7)
    ax.plot([i - .2, i + .2], [np.mean(y)] * 2, color=colors[1], lw=2.5)
    correct = sum(r['known_parameter_MAP_root_correct'] for r in rows)
    ax.text(i, 1.06, f'MAP {correct}/8', ha='center', fontsize=9)
ax.set_xticks(np.arange(4), ['0', '0.05', '0.2', '0.5']); ax.set_xlabel('Generating eta')
ax.set_ylabel('Conditional weight of the true root')
ax.set_xlim(-.5, 3.5); ax.set_ylim(-.02, 1.27)
ax.set_title('D  Root uncertainty persists at generating rates', loc='left', fontsize=11)
ax.text(.04, .99, 'True unrooted tree and fixed generating parameters\n8 families per eta; each eta has its own G draw', transform=ax.transAxes, fontsize=9, va='top')
fig.tight_layout(h_pad=2.2, w_pad=2.7)
directory = Path('docs/figures'); directory.mkdir(exist_ok=True)
for extension in ['png', 'pdf']:
    fig.savefig(directory / f'dtlx-causes.{extension}', dpi=190)
plt.close(fig)
print(json.dumps({k: v for k, v in summary.items() if k in ['eta_slice_summary', 'branch_refit_maximum_gain', 'selected_verification_maximum_delta']}, indent=2))
