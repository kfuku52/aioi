from common import *
from latest_six_refresh import METHODS
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def main():
    s=read(OUT/'summary.json')
    rows=list(lines(OUT/'family-scores.jsonl.gz'))
    plt.rcParams.update({'font.family':'Arial','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    fig,(ax,delta,cost)=plt.subplots(1,3,figsize=(13.4,4.15),gridspec_kw={'width_ratios':[1.25,1.08,1.05]})
    fig.subplots_adjust(left=.04,right=.986,wspace=.44,bottom=.22,top=.72)
    colours=['#626b74','#00796b','#cc7132']
    for j,(mode,label) in enumerate(zip(['rep','fixed','mixed'],['Representative','Fixed root','Root mixture'])):
        for i,m in enumerate(METHODS):
            if mode not in s['methods'][m]:continue
            d=s['methods'][m][mode]
            y=i+([0,-.21,.21][j] if m.startswith('aioi') else 0);x=100*d['f1'];lo,hi=np.array(d['f1_ci'])*100
            ax.errorbar(x,y,xerr=[[x-lo],[hi-x]],fmt=['o','s','D'][j],ms=4,color=colours[j],capsize=2,label=label if i==(0 if mode=='rep' else 2) else None)
    labels=[m.replace('_',' ') for m in METHODS]
    ax.set_yticks(range(6),labels);ax.invert_yaxis();ax.set_xlabel('Loss F1 (%)   → better');ax.legend(fontsize=8,loc='lower left',bbox_to_anchor=(-.31,1.05),ncol=3,frameon=False,columnspacing=.65,handlelength=1.)
    ax.set_title('A   Same 600 families',loc='left',y=1.23,weight='bold')
    for i,m in enumerate(METHODS[2:]):
        d=s['methods'][m]['contrasts']['all']['f1'];x=100*d['change'];lo,hi=np.array(d['ci'])*100
        delta.errorbar(x,i,xerr=[[x-lo],[hi-x]],color=colours[2],fmt='D',ms=5,capsize=3)
    delta.set_yticks(range(4),labels[2:]);delta.invert_yaxis();delta.axvline(0,ls='--',lw=1,color='#666666')
    delta.set_xlabel('Δ loss F1 (percentage points)\n→ favours mixing roots')
    delta.set_title('B   Root mixture minus fixed root',loc='left',y=1.23,weight='bold')
    data=[];cs=[];names=[]
    for mode,c in [('fixed',colours[1]),('mixed',colours[2])]:
        data.append([r[mode+'_cost']['wall']*1000 for r in rows if r['method']=='aioi_DTLX' and r['status']=='success']);cs.append(c)
        names.append('Fixed root' if mode=='fixed' else 'Root mixture')
    bp=cost.boxplot(data,orientation='horizontal',whis=1.5,showfliers=False,patch_artist=True,widths=.5,medianprops=dict(color='#101f26',linewidth=1.6))
    for b,c in zip(bp['boxes'],cs):b.set_facecolor(c);b.set_alpha(.65)
    high=max(max(line.get_xdata()) for line in bp['whiskers'])
    cost.set_xlim(0,high*1.07);cost.set_yticks([1,2],names);cost.invert_yaxis()
    cost.set_xlabel('Additional wall time (ms)\n← faster')
    cost.set_title('C   DTLX reporting time',loc='left',y=1.23,weight='bold')
    for a in (ax,delta,cost):
        a.grid(axis='x',alpha=.18);a.set_axisbelow(True);a.tick_params(axis='y',length=0)
    for ext in ('png','pdf'):fig.savefig(OUT/f'comparison.{ext}',bbox_inches='tight',dpi=200)
    plt.close(fig)
if __name__=='__main__':main()
