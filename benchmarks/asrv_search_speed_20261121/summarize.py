"""Summarize paired whole-search costs and compare the two standing inventories."""
import collections
import json
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def read(path):
    return json.loads(path.read_text())


def ratios(pairs, field):
    return [p['after'][field] / p['before'][field] for p in pairs]


def summarize(results, before, after):
    primary = read(results/'paired.json')['pairs']
    repeats = read(results/'replicates.json')['pairs']
    assert len(primary) == 8 and len(repeats) == 4
    for p in primary + repeats:
        if all(p[a]['status'] in ('success', 'partial') for a in ('before', 'after')):
            assert p['differences'] == []
    complete = [p for p in primary if p['split'] == 'confirmation' and p['datatype'] == 'codon'
                and all(p[a]['status'] == 'success' for a in ('before', 'after'))]
    before_rows = {(r['method'], r['dataset'], r['repetition']): r for r in read(before/'results.json')}
    after_rows = {(r['method'], r['dataset'], r['repetition']): r for r in read(after/'results.json')}
    assert before_rows.keys() == after_rows.keys() and len(after_rows) == 560
    agreement = {field: sum(before_rows[k][field] == v[field] for k, v in after_rows.items())
                 for field in ('status', 'objective', 'eta', 'tree_sha256', 'metrics')}
    out = dict(completed_confirmation_codon=len(complete), paired_median_wall_ratio=statistics.median(ratios(complete, 'wall')),
               paired_median_cpu_ratio=statistics.median(ratios(complete, 'cpu')),
               median_paired_rss_change_mib=statistics.median((p['after']['rss']-p['before']['rss'])/2**20 for p in complete),
               completed_codon_totals={a: sum(p[a]['wall'] for p in complete) for a in ('before', 'after')},
               primary_statuses={a: dict(collections.Counter(p[a]['status'] for p in primary)) for a in ('before', 'after')},
               repeated={}, standing_agreement=agreement)
    for name in sorted({p['family'] for p in repeats}):
        pairs = [p for p in primary + repeats if p['family'] == name]
        out['repeated'][name] = dict(n=len(pairs), wall_ratios=ratios(pairs, 'wall'),
                                     median_wall={a: statistics.median(p[a]['wall'] for p in pairs) for a in ('before', 'after')})
    (results/'summary.json').write_text(json.dumps(out, indent=2) + '\n')

    fig, axes = plt.subplots(1, 3, figsize=(8.1, 3.35), constrained_layout=True)
    for ax, field, unit, scale in zip(axes, ('wall', 'cpu', 'rss'), ('Wall time (s)', 'CPU time (s)', 'Peak RSS (MiB)'), (1, 1, 2**20)):
        data = [[p[a][field] / scale for p in complete] for a in ('before', 'after')]
        bp = ax.boxplot(data, widths=.48, showfliers=False, whis=1.5, patch_artist=True,
                        medianprops=dict(color='#172f3c', linewidth=1.8))
        for patch, color in zip(bp['boxes'], ('#c8d1d8', '#68b8a8')):
            patch.set(facecolor=color, edgecolor='#344954')
        ends = [y for w in bp['whiskers'] for y in w.get_ydata()]
        padding = max(.1, .09 * (max(ends) - min(ends)))
        ax.set_ylim(max(0, min(ends) - padding), max(ends) + padding)
        ax.set_xticks((1, 2), ('Before', 'After'))
        ax.set_title(unit + '\n↓ lower is better', fontsize=11, loc='left')
        ax.spines[['right', 'top']].set_visible(False)
        ax.grid(axis='y', alpha=.20)
        ax.set_axisbelow(True)
    fig.suptitle(f'Codon tree search · {len(complete)} paired families finishing within 180 s', x=.02, ha='left',
                 fontsize=13, fontweight='bold')
    for ext in ('png', 'pdf'):
        fig.savefig(results/f'codon-search.{ext}', dpi=175)
    plt.close(fig)


if __name__ == '__main__':
    summarize(*(Path(p) for p in sys.argv[1:]))
