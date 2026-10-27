"""Render-only QA: readable empty bins; no change to rows or calculations."""
import argparse
from pathlib import Path
import shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import fair_compare as f
from event_improvement_study import BASE,METHODS
from event_improvement_readout import LABELS,COLORS,point,save


def polish(base):
    summary=f.read(base/'confirmation/summary.json');binned=f.read(base/'confirmation/selectivity-bins.json')
    target=f.ROOT/'docs/figures/event-improvement-20261026-selectivity';archive=base/'original-render';archive.mkdir(exist_ok=True)
    for ext in ('.png','.svg'):
        if not (archive/('selectivity'+ext)).exists():shutil.copyfile(target.with_suffix(ext),archive/('selectivity'+ext))
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,2,figsize=(14,8.8),layout='constrained')
    for col,panel in enumerate(('IID','DCSstress')):
        table=summary['selectivity'][panel];den=table['aioi_DTLX_before']['denominators'];ax=axes[0,col]
        for i,m in enumerate(METHODS):point(ax,table[m]['all_families'],i,COLORS[i])
        ax.set_yticks(range(6),LABELS);ax.invert_yaxis();ax.axvline(0,color='#7e868c',lw=.8);ax.set_xlabel('Low-DCS selectivity (higher is better →)\nCov(removal, -DCS); all families')
        ax.set_title(f"{panel} · {den['families']} families / {den['baseline_D_nodes']} baseline D nodes\n{den['variable_DCS']} families with variable DCS",loc='left',fontweight='bold')
        ax=axes[1,col]
        for k,m in enumerate(('GeneRax_DTL','aioi_DTLX_before','aioi_DTLX_after')):
            color=COLORS[METHODS.index(m)]
            for item in [x for x in binned[panel] if x['method']==m]:
                if not item['nodes']:continue
                x=item['bin']+(k-1)*.22;y=item['removal'];v=y['value'];lo,hi=y['ci95']
                # A one-family bootstrap is degenerate; display its observed
                # rate without suggesting an informative population interval.
                if item['positive_families']<2:ax.plot(x,v,'o',color=color)
                else:ax.errorbar(x,v,yerr=[[max(0,v-lo)],[max(0,hi-v)]],fmt='o',color=color,capsize=3)
            ax.plot([],[],'o',color=color,label=LABELS[METHODS.index(m)])
        items=[x for x in binned[panel] if x['method']=='aioi_DTLX_before']
        for item in items:
            if not item['nodes']:ax.text(item['bin'],.06,'No baseline D',ha='center',color='#6a737b',fontsize=9)
        ax.set_xticks(range(3),[f"{label}\nn={item['nodes']}" for label,item in zip(['0','(0, 0.5)','[0.5, 1]'],items)])
        ax.set_xlim(-.5,2.5);ax.set_ylim(-.03,1.03);ax.set_ylabel('Removal fraction (↑ more removal)')
        ax.set_xlabel('Baseline DCS (low ← → high)\nSpecies-overlap confidence, Jaccard');ax.legend(frameon=False,fontsize=9)
        ax.set_title('Better selectivity: high on the left, low on the right',loc='left',fontsize=10)
    low=min(ax.get_xlim()[0] for ax in axes[0]);high=max(ax.get_xlim()[1] for ax in axes[0])
    for ax in axes[0]:ax.set_xlim(low,high)
    fig.suptitle('Duplication selection · baseline scores fixed before comparing methods',fontsize=15,fontweight='bold')
    fig.supxlabel('DCSstress is a separate conditional regime. One-family bins show descriptive rates without informative intervals.\n'
                  'Other intervals: family bootstrap 95%. Deletion includes topology changes and event reclassification.',fontsize=9)
    save(fig,target)
    f.dump(base/'figure-qa.json',dict(status='passed',change='Empty-bin label and one-family interval presentation only; original renders preserved',
           source_sha256=f.sha(__file__),summary_sha256=f.sha(base/'confirmation/summary.json'),bins_sha256=f.sha(base/'confirmation/selectivity-bins.json')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=BASE);o=p.parse_args();polish(o.directory.resolve())
