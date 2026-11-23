"""Plot the six prespecified methods from the independent confirmation."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument('data',type=Path)
parser.add_argument('destination',type=Path)
args=parser.parse_args()
with (args.data/'summary.json').open() as f: data=json.load(f)
with gzip.open(args.data/'family-metrics.csv.gz','rt') as f: families=list(csv.DictReader(f))
out=args.destination; out.mkdir(exist_ok=True,parents=True)
s=data['by_group']; methods=data['methods']; names=[m.replace('_',' ') for m in methods]
col=['#8b857e','#3c4c5c','#b98126','#87649c','#bd5434','#087f76']
cmap=LinearSegmentedColormap.from_list('green',['#f7f8f5','#cadfd8','#65a79a','#00695e'])
plt.rcParams.update({'font.family':'Arial','font.size':8,'axes.titlesize':9,'axes.labelsize':8,
 'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','axes.edgecolor':'#9ca7aa','text.color':'#1d3240'})
def save(fig,base):
    for ext in ('png','svg'):
        fig.savefig(out/f'{base}.{ext}',dpi=240,facecolor='white')
    plt.close(fig)

def matrix(ax,title,columns,fmt,limits,reverse=False):
    values=np.array([[np.nan if m[g] is None else m[g] for _,m in columns] for g in methods])
    cm=cmap.reversed() if reverse else cmap
    ax.imshow(values,cmap=cm,vmin=limits[0],vmax=limits[1],aspect='auto',interpolation='nearest')
    ax.set(yticks=range(6),yticklabels=names,xticks=range(len(columns)),xticklabels=[x[0] for x in columns])
    ax.xaxis.tick_top()
    ax.tick_params(axis='both',length=0,labelsize=7.0,pad=4)
    ax.set_title(title,loc='left',pad=9,fontweight='bold',fontsize=8.5)
    for edge in ax.spines.values():edge.set_visible(False)
    for i,row in enumerate(values):
        for j,v in enumerate(row):
            z=(v-limits[0])/(limits[1]-limits[0]);z=1-z if reverse else z
            ax.text(j,i,'–' if np.isnan(v) else format(v,fmt),ha='center',va='center',fontsize=7,
                    color='white' if np.isfinite(z) and z>.67 else '#213541')

def values(group,key,field=None):
    arms=s[group]['arms']
    return {m:arms[m][key] if field is None else arms[m]['events'][key][field] for m in methods}

def runtime(ax):
    rows=[r for r in families if r['panel']=='main']
    from collections import Counter
    support=Counter(r['family'] for r in rows if r['status']=='success')
    complete={f for f,n in support.items() if n==6}
    boxes=[[float(r['wall']) for r in rows if r['family'] in complete and r['method']==m] for m in methods]
    bp=ax.boxplot(boxes,orientation='horizontal',showfliers=False,whis=1.5,patch_artist=True,widths=.6,
       medianprops={'color':'#243a42'},whiskerprops={'color':'#748087'},capprops={'color':'#748087'})
    for p,c in zip(bp['boxes'],col):p.set(facecolor=c,alpha=.6,edgecolor=c)
    upper=max(float(np.max(w.get_xdata())) for w in bp['whiskers']);ax.set_xlim(0,upper*1.04)
    ax.set(yticks=range(1,7),yticklabels=names,xlabel='Wall time (s) ↓');ax.invert_yaxis()
    ax.tick_params(labelsize=7);ax.xaxis.set_major_locator(MaxNLocator(4));ax.grid(axis='x',alpha=.16)
    ax.set_title('D   Ordinary search at 1,000 nt',loc='left',fontweight='bold',fontsize=8.5)
labels=[('Pooled','main'),('Undated','main/undated_forward'),('Finite-time','main/finite_time_asymmetree')]
fig,axs=plt.subplots(2,2,figsize=(7.1,5.7))
fig.subplots_adjust(top=.88,bottom=.09,left=.15,right=.985,wspace=.52,hspace=.52)
matrix(axs[0,0],'A   Mean normalised RF ↓',[(l,values(g,'rf')) for l,g in labels],'.3f',(0,.05),True)
matrix(axs[0,1],'B   Directional transfer F1 ↑',[(l,values(g,'T2','f1')) for l,g in labels],'.3f',(0,1))
matrix(axs[1,0],'C   Event and root recovery ↑',[(k,values('main',k,'f1')) for k in ('D','Lobs','X')]+[('Root',values('main','root'))],'.2f',(0,1))
runtime(axs[1,1]);save(fig,'figure6')

levels=[('Small Nₑ','Ne0.1'),('Large Nₑ','Ne1.0')]
def pulse_columns(reg,k):
    return [(l,values(f'msc/{g}/{reg}',k)) for l,g in levels]+[('Pooled',values('msc/regime/'+reg,k))]
fig,axs=plt.subplots(2,2,figsize=(7.1,5.5))
fig.subplots_adjust(top=.89,bottom=.05,left=.15,right=.985,wspace=.51,hspace=.57)
matrix(axs[0,0],'A   False T on transfer-free loci ↓',pulse_columns('vertical','any_T2'),'.0%',(0,1),True)
matrix(axs[0,1],'B   Correct donor → recipient ↑',pulse_columns('transfer','direction'),'.0%',(0,1))
matrix(axs[1,0],'C   Reversed donor → recipient ↓',pulse_columns('transfer','reverse'),'.0%',(0,1),True)
matrix(axs[1,1],'D   Any X on transfer-free loci',pulse_columns('vertical','any_X'),'.0%',(0,1))
save(fig,'figure7')

regimes=['S','DL','DTL','X','DLX','DTLX']
fig,axs=plt.subplots(2,2,figsize=(7.35,5.25))
fig.subplots_adjust(top=.89,bottom=.05,left=.13,right=.99,wspace=.45,hspace=.54)
for j,(name,g) in enumerate(labels[1:]):
    matrix(axs[0,j],('A' if j==0 else 'B')+'   '+name+' · mean RF ↓',[(reg,values(g+'/'+reg,'rf')) for reg in regimes],'.3f',(0,.05),True)
    matrix(axs[1,j],('C' if j==0 else 'D')+'   '+name+' · transfer calls',
        [(reg+'\nF1 ↑',values(g+'/'+reg,'T2','f1')) if 'T' in reg else (reg+'\nFP ↓',values(g+'/'+reg,'any_T2'))
         for reg in regimes],'.2f',(0,1))
# Bottom panels combine two different endpoints. Neutral fill avoids implying a common direction.
for ax in axs[1,:]:
    ax.images[0].set_cmap(LinearSegmentedColormap.from_list('neutral',['#f2f5f2','#e4eae8']))
    for t in ax.texts:t.set_color('#213541')
save(fig,'figureS8')
