"""Absolute event accuracy and timed search distributions under each site model."""
import csv
import gzip
import json
from itertools import product

from common import OUT, METHODS, SETTINGS
from assess import GROUPS

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.patches import Patch
import numpy as np

RATE_LABELS=['Equal','+I','+G4','+G4+I','+R4','+R4+I']
METHOD_NAMES=[m.replace('_',' ') for m in METHODS]
GROUP_NAMES=['DNA','Protein','Codon','DNA · 25% invariant']
COLORS=['#85969b','#aa6684','#388399','#7cb1c3','#bb6e26','#ddaa6a']
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','pdf.fonttype':42,'savefig.facecolor':'white'})


def save(fig,name):
    for ext in ('png','pdf'):fig.savefig(OUT/(name+'.'+ext),dpi=175)
    plt.close(fig)


def heat(table,groups,metrics,title,file):
    fig,axes=plt.subplots(len(groups),len(metrics),figsize=(4.1*len(metrics)+1.3,2.60*len(groups)+1.55),squeeze=False)
    fig.subplots_adjust(left=.128,right=.987,top=1-1.30/fig.get_figheight(),bottom=.60/fig.get_figheight(),hspace=.39,wspace=.15)
    fig.text(.035,.98,title,fontsize=19,va='top',weight='bold',color='#193b46')
    fig.text(.035,.98-.35/fig.get_figheight(),'Each row uses the same families across all six methods and site models. Arrows show the better direction.',va='top',fontsize=10.8)
    for j,(metric,label,higher) in enumerate(metrics):
        def estimate(r):
            rec=r['method'].split('_')[1]
            if metric in ('T2_f1','T2_fpr') and 'T' not in rec or metric=='X_f1' and 'X' not in rec:return np.nan
            x=r[metric]
            return float(x) if x!='' else np.nan
        scales=[estimate(table[p,t,m,s]) for (p,t),m,s in product(groups,METHODS,SETTINGS)]
        lo,hi=np.nanmin(scales),np.nanmax(scales)
        norm=Normalize(lo,hi+1e-10)
        cmap=plt.get_cmap('YlGnBu' if higher else 'YlGnBu_r').resampled(256).with_extremes(bad='#f0f1f0')
        for i,(p,t) in enumerate(groups):
            ax=axes[i,j]
            vals=np.array([[estimate(table[p,t,m,s]) for s in SETTINGS] for m in METHODS])
            ax.imshow(vals,cmap=cmap,norm=norm,aspect='auto')
            ax.set_xticks(range(6),RATE_LABELS,fontsize=8.8)
            ax.set_yticks(range(6),METHOD_NAMES if j==0 else [],fontsize=9)
            ax.tick_params(length=0)
            if i==0:ax.set_title(label,fontsize=12,weight='bold',pad=7,loc='center')
            if j==0:
                n=table[p,t,METHODS[0],SETTINGS[0]]['n']
                name=GROUP_NAMES[GROUPS.index((p,t))]
                ax.text(-.022,1.045,f'{name}\nn={n}',transform=ax.transAxes,ha='right',va='bottom',fontsize=9,color='#244e60',weight='bold')
            for (y,x),v in np.ndenumerate(vals):
                col=cmap(norm(v)) if np.isfinite(v) else (1,1,1,1)
                fg='white' if sum(a*b for a,b in zip(col,(.2126,.7152,.0722)))<.51 else '#1b3036'
                ax.text(x,y,'—' if not np.isfinite(v) else (f'{v*100:.1f}' if metric in ('root','T2_fpr') else f'{v:.3f}'),
                        ha='center',va='center',fontsize=9,color=fg)
            for spine in ax.spines.values():spine.set_visible(False)
            ax.axhline(1.5,color='white',lw=1.3)
    fig.text(.035,.018,'Dark blue is better within each metric. Dashes mark event classes absent from the model. F1 uses pooled event matches.',fontsize=9,color='#425963')
    save(fig,file)


def timing(families,sets):
    fig,axes=plt.subplots(2,2,figsize=(14,8.4))
    fig.subplots_adjust(left=.075,right=.986,top=.83,bottom=.12,wspace=.19,hspace=.46)
    fig.text(.075,.965,'Wall time per family',fontsize=20,weight='bold',va='top',color='#193b46')
    fig.text(.075,.911,'One thread per search  ·  lower is better  ·  axes are linear with separate panel scales',va='top',fontsize=11)
    fig.legend(handles=[Patch(color=c,label=l) for c,l in zip(COLORS,RATE_LABELS)],loc='upper right',ncol=6,bbox_to_anchor=(.99,.97),frameon=False,columnspacing=1.1)
    for ax,(p,t),name in zip(axes.flat,GROUPS,GROUP_NAMES):
        ids=set(sets[p+'/'+t])
        subset=[r for r in families if r['panel']==p and r['type']==t and r['family'] in ids]
        high=0
        for j,(s,color) in enumerate(zip(SETTINGS,COLORS)):
            values=[[float(r['wall']) for r in subset if r['setting']==s and r['method']==m] for m in METHODS]
            boxes=ax.boxplot(values,positions=np.arange(6)+(j-2.5)*.135,widths=.105,patch_artist=True,whis=1.5,showfliers=False,
                             boxprops=dict(edgecolor=color,facecolor=color),whiskerprops=dict(color=color),
                             capprops=dict(color=color),medianprops=dict(color='#132d35',linewidth=.9))
            high=max(high,max(max(w.get_ydata()) for w in boxes['whiskers']))
        ax.set(xlim=(-.55,5.55),ylim=(0,max(high,.01)*1.08),ylabel='Wall seconds ↓')
        ax.set_xticks(range(6),['DL','DTL','DL','DLX','DTL','DTLX'])
        for x,engine in ((.5,'GeneRax'),(3.5,'aioi')):
            ax.text(x,-.14,engine,transform=ax.get_xaxis_transform(),ha='center',fontsize=9,weight='bold')
        ax.set_title(f'{name}    n={len(ids)}',loc='left',fontsize=13,weight='bold')
        ax.axvline(1.5,ls=':',color='#bdc6c9',lw=.8)
        ax.grid(axis='y',alpha=.22);ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False)
    fig.text(.075,.02,'Boxes span the IQR. Whiskers and plotting limits omit points beyond 1.5 IQR. All paired observations contribute to statistics.',fontsize=10,color='#415961')
    save(fig,'wall-time')


def main():
    with (OUT/'summary.csv').open() as f:table={(r['panel'],r['type'],r['method'],r['setting']):r for r in csv.DictReader(f) if r['scope']=='common36'}
    with gzip.open(OUT/'families.csv.gz','rt') as f:families=list(csv.DictReader(f))
    sets=json.loads((OUT/'common_families.json').read_text())
    heat(table,GROUPS,[('T2_f1','Directed transfer F1 ↑',True),('T2_fpr','False transfer families (%) ↓',False),
                      ('root','Correct roots (%) ↑',True)],'Transfer detection and rooting','transfer-roots')
    heat(table,GROUPS,[('D_f1','Duplication F1 ↑',True),('Lobs_f1','Observable loss F1 ↑',True),
                      ('X_f1','Discordance F1 ↑',True),('rf','Normalized RF ↓',False)],'Reconciliation and unrooted tree accuracy','events-rf')
    timing(families,sets)

if __name__=='__main__':main()
