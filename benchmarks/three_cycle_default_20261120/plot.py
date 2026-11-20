"""Draw the archived simulation root accuracies and matched timing distributions."""
import gzip
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'docs/validation/three-cycle-default-20261120'
COLORS=['#647a86','#147b72']


def timing(ax,values,labels,ylabel):
    boxes=ax.boxplot(values,showfliers=False,whis=1.5,widths=.55,patch_artist=True,
                     tick_labels=labels,medianprops={'color':'#222','linewidth':1.5})
    for b,c in zip(boxes['boxes'],COLORS):
        b.set(facecolor=c,alpha=.7)
    hi=max(max(w.get_ydata()) for w in boxes['whiskers'])
    ax.set(ylim=(0,1.06*hi),ylabel=ylabel)


def main():
    families=list(map(json.loads,gzip.open(OUT/'families.jsonl.gz','rt')))
    assert len(families)==540 and all(r['status']=='success' for r in families)
    kernels=json.loads((OUT/'kernel.json').read_text())['rows']
    groups=[families,[r for r in families if r['condition'].startswith('alternate')]]
    fig,axes=plt.subplots(1,3,figsize=(11,3.7),gridspec_kw={'width_ratios':[1.28,1,1]},layout='constrained')
    for i,(arm,name) in enumerate([('old','1 cycle'),('new','3 cycles')]):
        vals=[100*np.mean([r[arm] for r in subset]) for subset in groups]
        bars=axes[0].bar(np.arange(2)+(i-.5)*.32,vals,.32,color=COLORS[i],label=name)
        axes[0].bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
    axes[0].set(xticks=[0,1],xticklabels=['All\n(n = 540)','Alternate cycles\n(n = 216)'],
                ylim=(0,110),yticks=[0,25,50,75,100],ylabel='Correct top-ranked roots (%)')
    timing(axes[1],[[1000*r[k]['warm_kernel_wall'] for r in kernels] for k in ('old','new')],
           ['Prototype','Optimized'],'Scoring time (ms)')
    timing(axes[2],[[r['cost'][k]['wall'] for r in families] for k in ('old','new')],
           ['0.1.38','0.1.39'],'Full search and report (s)')
    for ax,title in zip(axes,['Root accuracy · higher is better','3-cycle scoring · lower is better','Full run · lower is better']):
        ax.set_title(title,loc='left',fontsize=11,fontweight='bold')
        ax.spines[['top','right']].set_visible(False)
        ax.set_axisbelow(True)
        ax.yaxis.grid(color='#e3e8e6',linewidth=.6)
    axes[0].legend(loc='upper center',bbox_to_anchor=(.5,-.21),frameon=False,ncol=2)
    axes[1].set_xlabel('24 matched families')
    axes[2].set_xlabel('540 matched families')
    for ext in ('png','pdf'):fig.savefig(OUT/('comparison.'+ext),dpi=180)
    plt.close(fig)

if __name__=='__main__':
    main()
