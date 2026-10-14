"""Standalone scientific figures for the registered budget ladder."""
import argparse
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    s = json.loads((a.directory / 'analysis.json').read_text())
    a.output.mkdir(parents=True, exist_ok=True)
    caps, species, models = [6000, 20000, 60000], [8, 16, 32], ['DL', 'DTL', 'DTLX']
    variants = ['dated', 'undated', 'scaled']
    colors = {'dated': '#24789c', 'undated': '#44484d', 'scaled': '#c47731'}
    markers = {'dated': 'o', 'undated': 's', 'scaled': '^'}
    styles = {'dated': '-', 'undated': '--', 'scaled': ':'}
    group = {(r['species'], r['cap'], r['method']): r for r in s['aggregates']}
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'figure.dpi': 170})

    def save(fig, name):
        for extension in ['png', 'pdf']:
            fig.savefig(a.output / f'{name}.{extension}')
        plt.close(fig)

    fig, axes = plt.subplots(3, 3, figsize=(15, 12), sharex=True, layout='constrained')
    methods = [v + '_' + m for v in variants for m in models]
    states = [('success', '#24789c'), ('partial', '#c7c9cd'), ('failed', '#c47731'),
              ('timeout', '#e2ba67'), ('late', '#ab7d9e'), ('missing', '#ffffff')]
    for i, n in enumerate(species):
        for j, cap in enumerate(caps):
            ax = axes[i, j]
            left = np.zeros(len(methods))
            for state, color in states:
                values = np.array([100 * group[n, cap, m]['statuses'][state] / group[n, cap, m]['eligible'] for m in methods])
                ax.barh(methods, values, left=left, color=color, edgecolor='white', linewidth=.4, label=state)
                left += values
            ax.invert_yaxis()
            ax.set_xlim(0, 100)
            ax.set_title(f'{n} species, cap {cap:,}' + (' (n=8)' if n == 32 else ' (n=32)'))
            ax.set_xlabel('Scheduled families (%)')
            ax.grid(axis='x', alpha=.2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncol=6)
    fig.suptitle('Operational search termination and missing outputs\n300 s / 200 rounds at every cap; success does not certify global optimality', fontsize=13)
    save(fig, 'completion')

    for value, bounds, ylabel, name in [
            ('rf', 'missing_RF_range', 'Normalized unrooted RF', 'RF-coverage'),
            ('root_accuracy', 'missing_root_range', 'Correct root fraction', 'root-coverage')]:
        fig, axes = plt.subplots(3, 3, figsize=(14, 11), sharey=True, layout='constrained')
        for i, n in enumerate(species):
            for j, model in enumerate(models):
                ax = axes[i, j]
                for k, variant in enumerate(variants):
                    groups = [group[n, cap, variant + '_' + model] for cap in caps]
                    positions = np.arange(3) + (k - 1) * .16
                    values = [g[value] for g in groups]
                    ax.plot(positions, values, color=colors[variant], marker=markers[variant],
                            linestyle=styles[variant], label=variant, lw=1.3, ms=5)
                    for x, g in zip(positions, groups):
                        ax.vlines(x, *g[bounds], color=colors[variant], lw=5, alpha=.23)
                        ax.annotate(f"{g['outputs']}/{g['eligible']}", (x, 1.035), ha='center', fontsize=7,
                                    rotation=90, color=colors[variant])
                ax.set_title(f'{n} species / {model}' + (' (stress)' if n == 32 else ''))
                ax.set_xticks(range(3), ['6k', '20k', '60k'])
                ax.set_xlabel('Counted evaluation cap')
                ax.set_ylabel(ylabel)
                ax.set_ylim(-.025, 1.16)
                ax.set_xlim(-.4, 2.4)
                ax.grid(axis='y', alpha=.2)
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='outside lower center', ncol=3)
        fig.suptitle('Dots: returned-tree accuracy; spans: full-cohort missing-output bounds\nSpans are best/worst ranges, not confidence intervals; labels: outputs / scheduled', fontsize=13)
        save(fig, name)

    for field, ylabel, name in [('median_wall', 'Whole-command wall (s)', 'wall'),
                               ('median_RSS_MiB', 'Process peak RSS (MiB)', 'memory')]:
        fig, axes = plt.subplots(3, 3, figsize=(14, 10), sharey=True, layout='constrained')
        for i, n in enumerate(species):
            for j, model in enumerate(models):
                ax = axes[i, j]
                for variant in variants:
                    groups = [group[n, cap, variant + '_' + model] for cap in caps]
                    ax.plot(range(3), [g[field] for g in groups], color=colors[variant], marker=markers[variant],
                            linestyle=styles[variant], label=variant)
                ax.set_title(f'{n} species / {model}' + (' (n=8)' if n == 32 else ' (n=32)'))
                ax.set_xticks(range(3), ['6k', '20k', '60k'])
                ax.set_xlabel('Counted evaluation cap')
                ax.set_ylabel(ylabel)
                ax.set_yscale('log')
                ax.grid(alpha=.2)
                if i == 0:
                    ax.legend()
        fig.suptitle('Median resources across all attempts, including partials/failures/timeouts\nOne repeat; equal ceilings, unequal consumed work; external host load not controlled', fontsize=13)
        save(fig, name)

    for metric, ci, ylabel, name in [('rf_delta', 'rf_delta_CI', 'RF change (higher cap minus lower)', 'RF-marginal'),
                                    ('root_delta', 'root_delta_CI', 'Root accuracy change (higher minus lower)', 'root-marginal')]:
        fig, axes = plt.subplots(3, 3, figsize=(14, 10), sharey=True, layout='constrained')
        for i, n in enumerate(species):
            for j, model in enumerate(models):
                ax = axes[i, j]
                for k, variant in enumerate(variants):
                    for q, (low, high) in enumerate([(6000, 20000), (20000, 60000)]):
                        r = next(r for r in s['budget_effects'] if r['species'] == n and r['method'] == variant + '_' + model and r['low'] == low and r['high'] == high)
                        value = r[metric]
                        position = q + (k - 1) * .18
                        if value is not None:
                            ax.scatter(position, value, color=colors[variant], marker=markers[variant],
                                       label=variant if q == 0 else None, zorder=3)
                            if r[ci] is not None:
                                ax.vlines(position, *r[ci], color=colors[variant], lw=1.5)
                            ax.annotate(str(r['pairs']), (position, value), xytext=(0, 8),
                                        textcoords='offset points', ha='center', color=colors[variant], fontsize=8)
                ax.axhline(0, color='#777', lw=.8)
                ax.set_title(f'{n} species / {model}' + (' (n=8)' if n == 32 else ' (n=32)'))
                ax.set_xticks([0, 1], ['6k→20k', '20k→60k'])
                ax.set_xlim(-.45, 1.45)
                ax.set_ylabel(ylabel)
                ax.grid(axis='y', alpha=.2)
                if i == 0:
                    ax.legend()
        fig.suptitle('Marginal benefit: both-output family pairs only\nExploratory 95% family bootstrap intervals, no multiplicity correction; labels: pair counts', fontsize=13)
        save(fig, name)
    print('Scientific figures written:', a.output)


if __name__ == '__main__':
    main()
