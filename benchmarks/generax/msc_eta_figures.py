"""Point estimates from the equal-budget study; family intervals are in the report."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def main():
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();a=json.loads((o.study/'analysis.json').read_text());o.output.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':9,'svg.hashsalt':'aioi-msc-eta-20261013'})
    fig,axes=plt.subplots(1,3,figsize=(12,4.5));methods=['DTLX','proposal','regularized'];colors=['#355c7d','#7796a8','#ce8054'];labels=['DTLX','MSC proposal',f"MSC penalty (λ={a['selected_strength']})"]
    for i,(method,color,label) in enumerate(zip(methods,colors,labels)):
        xs=np.arange(4)+(i-1)*.25
        axes[0].bar(xs,[a['eta_strata'][str(v)][method]['eta_MAE'] for v in [0,.15,.3,.6]],.23,color=color,label=label)
        suites=['pure-X1','DTLX','MSC','MLMSC-II'];axes[1].bar(xs,[a['results'][s]['methods'][method]['family_mean_RF'] for s in suites],.23,color=color)
        if method!='DTLX':
            axes[2].plot([a['results'][s]['comparisons'][method]['median_paired_wall_ratio'] for s in suites],np.arange(4)+(i-1.5)*.12,'o',c=color,label=label)
    axes[0].set_xticks(range(4),['0','.15','.3','.6']);axes[0].set_xlabel('Generating X1 η (12 independent families)');axes[0].set_ylabel('Family mean absolute η error');axes[0].set_title('η accuracy: controlled X1 suites',loc='left')
    axes[1].set_xticks(range(4),['Pure X1','DTLX','MSC','Joint']);axes[1].set_ylabel('Family mean normalized unrooted RF');axes[1].set_title('Tree accuracy: all emitted partials included',loc='left')
    axes[2].axvline(1,color='#888',ls='--',lw=1);axes[2].set_yticks(range(4),['Pure X1','DTLX','MSC','Joint']);axes[2].set_ylim(3.5,-.5);axes[2].set_xlabel('Median paired wall ratio (assistance / DTLX)');axes[2].set_title('Speed: all diagnostic costs included',loc='left')
    for ax in axes:ax.spines[['top','right']].set_visible(False);ax.grid(axis='y' if ax!=axes[2] else 'x',alpha=.2);ax.set_axisbelow(True)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.03));fig.suptitle('Local MSC eta assistance: equal 200,000 total counted evaluations / 60 s / 1 thread',x=.05,ha='left',fontsize=12);fig.subplots_adjust(left=.07,right=.98,top=.8,bottom=.24,wspace=.38)
    fig.savefig(o.output/'msc_eta_comparison.png',dpi=180);svg=o.output/'msc_eta_comparison.svg';fig.savefig(svg,metadata={'Date':None});svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n');plt.close(fig)

if __name__=='__main__':main()
