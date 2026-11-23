"""Draw all seven arms for each endpoint, with matched family denominators."""
from pathlib import Path
import argparse
import csv
import gzip
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

cli=argparse.ArgumentParser()
cli.add_argument('comparison',type=Path);cli.add_argument('six',type=Path);cli.add_argument('destination',type=Path)
args=cli.parse_args()
s=json.loads((args.comparison/'summary.json').read_text())
methods=s['methods'];names=[m.replace('_',' ') for m in methods]
g=s['groups'];primary=g['main']['qualified']
out=args.destination;out.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'Arial','font.size':8,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(3,2,figsize=(7.2,7.5))
fig.subplots_adjust(left=.15,right=.98,bottom=.075,top=.91,wspace=.60,hspace=.68)
cmap=LinearSegmentedColormap.from_list('teal',['#f6f7f3','#dbe6e1','#70aaa7','#146765'])
def matrix(ax,caption,series,low,high,reverse,fmt):
    arr=np.array([[v[m] if v[m] is not None else np.nan for _,v in series] for m in methods])
    ax.imshow(arr,vmin=low,vmax=high,aspect='auto',interpolation='nearest',cmap=cmap.reversed() if reverse else cmap)
    ax.set(yticks=range(7),yticklabels=names,xticks=range(len(series)),xticklabels=[k for k,_ in series])
    ax.xaxis.tick_top();ax.tick_params(length=0,labelsize=7,pad=3)
    ax.set_title(caption,loc='left',fontsize=9,fontweight='bold',pad=7)
    for spine in ax.spines.values():spine.set_visible(False)
    for i,row in enumerate(arr):
        for j,val in enumerate(row):
            z=(val-low)/(high-low)
            if reverse:z=1-z
            ax.text(j,i,'–' if np.isnan(val) else format(val,fmt),ha='center',va='center',fontsize=7.4,color='white' if z>.72 else '#1c3337')
def column(group,subset,k):
    d=g[group][subset]
    return {m:d['methods'][m][k] for m in methods}
def columns(group,k):
    return [(f'{lbl}\nn = {g[group][subset]["n"]:,}', column(group,subset,k)) for lbl,subset in [('Qualified','qualified'),('All complete','complete')]]
matrix(axs[0,0],'A   Mean normalised RF ↓',columns('main','rf'),0,.025,True,'.4f')
matrix(axs[0,1],'B   Directional transfer micro-F1 ↑',columns('main','f1'),0,.6,False,'.3f')
matrix(axs[1,0],'C   False T on vertical loci ↓',columns('msc/vertical','fpr'),0,1,True,'.1%')
matrix(axs[1,1],'D   Correct direction on transfer loci ↑',columns('msc/transfer','direction'),0,1,False,'.1%')
matrix(axs[2,0],'E   Event micro-F1, qualified families ↑',[(lbl,column(group,'qualified',k)) for lbl,group,k in [('D\nMain','main','D_f1'),('Loss\nMain','main','L_f1'),('Transfer\nCoalescent','msc','f1')]],0,1,False,'.3f')
def read_metrics(path):
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f))
new=read_metrics(args.comparison/'family-metrics.csv.gz')
families={r['family'] for r in new if r['panel']=='main' and r['status']=='success'}
rows=read_metrics(args.six/'family-metrics.csv.gz')+new
boxes=[[float(r['wall']) for r in rows if r['method']==m and r['family'] in families] for m in methods]
assert all(len(x)==primary['n'] for x in boxes)
ax=axs[2,1];bp=ax.boxplot(boxes,orientation='horizontal',showfliers=False,whis=1.5,widths=.55,patch_artist=True,
    medianprops={'color':'#1c343c'},whiskerprops={'color':'#6d797d'},capprops={'color':'#6d797d'})
for box,col in zip(bp['boxes'],['#8b857e','#3c4c5c','#b98126','#87649c','#bd5434','#087f76','#4968a0']):box.set(facecolor=col,alpha=.65)
ax.set(xlim=(0,max(max(w.get_xdata()) for w in bp['whiskers'])*1.05),yticks=range(1,8),yticklabels=names,xlabel='Elapsed time (s) ↓')
ax.tick_params(labelsize=7);ax.invert_yaxis();ax.grid(axis='x',alpha=.15)
ax.set_title('F   End-to-end time, qualified families',loc='left',fontsize=9,fontweight='bold')
fig.canvas.draw()
canvas=fig.canvas.get_renderer()
for ax in axs.flat:
    for artist in (ax._left_title, ax.xaxis.label, *ax.get_yticklabels()):
        if artist.get_text() and artist.get_visible():
            box=artist.get_window_extent(canvas)
            assert fig.bbox.contains(box.x0,box.y0) and fig.bbox.contains(box.x1,box.y1),artist.get_text()
for ext in ('png','svg','pdf'):fig.savefig(out/f'figure8.{ext}',dpi=240,facecolor='white')
plt.close(fig)
