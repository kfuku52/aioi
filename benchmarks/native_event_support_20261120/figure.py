"""Paired F1 intervals and whole-process timing on the independent families."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from inputs import OUT,ROOT,lines,read

def main():
    summary=read(OUT/'independent.json')
    before=read(ROOT/'docs/validation/dtx-root-support-20261120/summary.json')['contrasts']['primary']
    rows=[r for r in lines(OUT/'independent-families.jsonl.gz') if r['status']=='success']
    fig,(effect,cost)=plt.subplots(1,2,figsize=(9.4,3.5),gridspec_kw={'width_ratios':[1.28,1]})
    fig.subplots_adjust(left=.16,right=.98,bottom=.25,top=.76,wspace=.67)
    for k,y in [('D',2),('T2',1),('X',0)]:
        for dataset,offset,color,marker,label in [(before,.13,'#737e88','s','Previous 600'),(summary['contrast'],-.13,'#007d76','o','New 600')]:
            stat=dataset[k]['f1']
            x=100*stat['change']
            lo,hi=[100*v for v in stat['ci']]
            effect.errorbar(x,y+offset,xerr=[[x-lo],[hi-x]],fmt=marker,color=color,capsize=3,
                            markersize=5,label=label if k=='D' else None)
    effect.axvline(0,color='#666666',lw=.9,ls='--')
    effect.set_yticks(range(3),['Discordance (X)','Directed transfer (T2)','Duplication (D)'])
    effect.set_ylim(-.45,2.45)
    effect.set_xlabel('Change in F1 (percentage points)\n← fixed root better     mixed roots better →')
    effect.legend(loc='lower left',bbox_to_anchor=(-.02,1.02),ncol=2,frameon=False,fontsize=8)
    effect.set_title('A   Effect of mixing roots',loc='left',y=1.23,weight='bold')
    times=[[r['cost'][arm]['wall'] for r in rows] for arm in ('old','new')]
    b=cost.boxplot(times,orientation='horizontal',whis=1.5,showfliers=False,patch_artist=True,
                   medianprops={'color':'#202830','linewidth':1.6},widths=.5)
    for box,color in zip(b['boxes'],['#b8bec4','#59aea4']):box.set_facecolor(color)
    end=max(max(line.get_xdata()) for line in b['whiskers'])
    cost.set_xlim(0,end*1.04)
    cost.set_yticks([1,2],['Loss only','Loss + D/X'])
    cost.invert_yaxis()
    cost.set_xlabel('Full search wall time (s)\n← faster')
    cost.set_title('B   New 600 families',loc='left',y=1.23,weight='bold')
    for ax in (effect,cost):
        ax.grid(axis='x',alpha=.16)
        ax.spines[['top','right']].set_visible(False)
        ax.set_axisbelow(True)
    for ext in ('png','pdf'):
        fig.savefig(OUT/f'performance.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)

if __name__=='__main__':main()
