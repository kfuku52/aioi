"""Static scientific figure from the frozen paired local-MSC study."""
import argparse,json
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
import numpy as np

def main():
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();o.output.mkdir(parents=True,exist_ok=True)
    analysis=json.loads((o.study/'analysis.json').read_text());rows=json.loads((o.study/'results.json').read_text());pairs=defaultdict(dict)
    for r in rows:pairs[r['dataset']][r['method']]=r
    plt.rcParams.update({'font.size':10,'svg.hashsalt':'aioi-local-msc-20261013'})
    fig,(left,right)=plt.subplots(1,2,figsize=(10.5,4.2),gridspec_kw={'width_ratios':[1,1.4]})
    suites=['X1','MSC','MLMSC-II'];rng=np.random.default_rng(2026101723)
    for i,suite in enumerate(suites):
        r=analysis['results'][suite];center=r['paired_family_mean_delta_RF'];lo,hi=r['CI95_family_bootstrap']
        left.errorbar(center,i,xerr=np.array([[center-lo],[hi-center]]),fmt='o',color='#254e70',capsize=5,lw=2)
        left.text(.0048,i,f"{r['wins']} / {r['ties']} / {r['losses']}",ha='left',va='center',fontsize=9)
        ps=[v for v in pairs.values() if v['DTLX']['suite']==suite]
        ratios=np.array([v['DTLX_localMSC']['wall_seconds']/v['DTLX']['wall_seconds'] for v in ps]);partial=np.array([any(z['status']=='partial' for z in v.values()) for v in ps]);jitter=rng.uniform(-.13,.13,len(ps))
        for flag,color in [(False,'#607d8b'),(True,'#c27b23')]:
            right.scatter(ratios[partial==flag],i+jitter[partial==flag],s=13,c=color,alpha=.65,label=('Evaluation-capped pair' if flag else 'Completed pair') if i==1 else None)
        right.scatter(r['median_paired_wall_ratio'],i,marker='D',s=45,c='#1c2632',zorder=4,label='Paired median' if i==1 else None)
        right.text(2.1,i,f"{r['median_paired_wall_ratio']:.3f}×",ha='left',va='center',fontsize=9)
    for ax in [left,right]:
        ax.set_yticks(range(3),suites);ax.set_ylim(2.65,-.6);ax.spines[['top','right']].set_visible(False);ax.grid(axis='x',alpha=.2)
    left.axvline(0,color='#888',lw=1,ls='--');left.set_xlim(-.001,.0065);left.set_xticks([0,.002,.004]);left.set_xlabel('Family mean Δ normalized unrooted RF\n(local MSC − DTLX; lower is better)');left.set_title('Accuracy: 95% family bootstrap intervals',loc='left',fontsize=11);left.text(.0048,-.37,'Win / tie / loss',ha='left',fontsize=9)
    right.axvline(1,color='#888',lw=1,ls='--');right.set_xscale('log');right.set_xlim(.45,2.65);right.set_xticks([.5,.75,1,1.5,2]);right.xaxis.set_major_formatter(ScalarFormatter());right.minorticks_off();right.set_xlabel('Paired end-to-end wall ratio\n(local MSC / DTLX; lower is faster)');right.set_title('Timing: every input pair, including guide costs',loc='left',fontsize=11);right.legend(loc='upper left',fontsize=8,frameon=False,bbox_to_anchor=(0,-.27),ncol=2)
    fig.suptitle('Local MSC candidate selection: 136 input pairs / 26 independent families',x=.05,ha='left',fontsize=13)
    fig.subplots_adjust(left=.1,right=.98,top=.79,bottom=.29,wspace=.37)
    fig.savefig(o.output/'local_msc_comparison.png',dpi=180)
    svg=o.output/'local_msc_comparison.svg';fig.savefig(svg,metadata={'Date':None});svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    plt.close(fig)

if __name__=='__main__':main()
