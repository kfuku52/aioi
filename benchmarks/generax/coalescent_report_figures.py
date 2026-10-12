"""Optional static research figure from the frozen unknown-branch summary."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['svg.hashsalt'] = 'aioi-msc-unknown'
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
def main():
    data = json.loads((ROOT/'docs/validation/msc-unknown-summary.json').read_text())
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True, layout='constrained')
    methods = ['known', 'unknown0.1', 'unknown1', 'unknown10']
    labels = ['Known edges', 'Prior mean 0.1', 'Prior mean 1', 'Prior mean 10']
    for ax, sites in zip(axes, [100, 500]):
        cell = data['results'][f'8-species:n{sites}']
        for j, m in enumerate(methods):
            pair = cell['pairs'][m+'-sequence'];delta = pair['delta']
            lo, hi = pair['CI95_pooled']
            ax.errorbar(delta, j, xerr=[[delta-lo], [hi-delta]], fmt='o', capsize=4,
                        color='#2166ac' if m == 'known' else '#c96b25', markersize=6)
        ax.axvline(0, color='#626262', linestyle='--', linewidth=1)
        ax.set_title(f"8 species, {sites} sites\nSequence RF = {cell['methods']['sequence']['RF']:.4f}")
        ax.set_xlabel('RF difference from sequence-only')
        ax.set_yticks(range(4), labels)
        ax.grid(axis='x', color='#dddddd', linewidth=.6)
        ax.set_xlim(-.23, .17)
    axes[0].invert_yaxis()
    fig.suptitle('Unknown coalescent edges: prior sensitivity', fontsize=13)
    output = ROOT/'docs/figures';output.mkdir(exist_ok=True)
    for suffix in ['png', 'svg']:
        path = output/f'msc-unknown-prior-sensitivity.{suffix}'
        fig.savefig(path, dpi=180, metadata={'Date': None} if suffix == 'svg' else None)
        if suffix == 'svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
    plt.close(fig)
    print('Saved paired genealogy bootstrap figure (pooled 95% intervals; 24 genealogies per panel).')

if __name__ == '__main__':
    main()
