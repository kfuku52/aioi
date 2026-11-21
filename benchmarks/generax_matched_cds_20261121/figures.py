"""Six aligned method groups per panel, with no family points or outlier marks."""
import csv
import gzip
import json
from pathlib import Path

from analyze import MODES, METHODS, OUT, TYPE_NAME, TYPES

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np

COLORS = ('#267397', '#bc701b', '#24785e')
METHOD_LABELS = ['DL','DTL','DL','DLX','DTL','DTLX']
METRICS = [('root','Correct root (%) ↑'), ('rf','Mean normalized RF ↓'),
           ('D_f1','Duplication F1 ↑'), ('T2_f1','Directed transfer F1 ↑'),
           ('Lobs_f1','Observable loss F1 ↑'), ('X_f1','Local discordance F1 ↑')]
DESCRIPTION = dict(ml='Family-specific fitted parameters', controlled='Common fixed parameters')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                     'font.family':'DejaVu Sans','pdf.fonttype':42,'savefig.facecolor':'white'})


def base(ax):
    ax.set_xlim(-.55,5.55)
    ax.set_xticks(range(6), METHOD_LABELS)
    for x,name in ((.5,'GeneRax'),(3.5,'aioi')):
        ax.text(x,-.185,name,transform=ax.get_xaxis_transform(),ha='center',va='top',
                fontsize=9,weight='bold',color='#435864',clip_on=False)
    ax.axvline(1.5,color='#bccbd1',lw=.7,ls=':',zorder=0)
    ax.tick_params(length=0,pad=5)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#e1e7ea',linewidth=.7)
    ax.spines[['bottom','left']].set_color('#a9b8bf')


def layout(fig, title, subtitle):
    fig.text(.075,.968,title,ha='left',va='top',fontsize=20,weight='bold',color='#203640')
    fig.text(.075,.914,subtitle,ha='left',va='top',fontsize=11,color='#435864')
    fig.legend(handles=[Patch(color=c,label=TYPE_NAME[t]) for t,c in zip(TYPES,COLORS)],
               loc='upper right',bbox_to_anchor=(.976,.977),frameon=False,ncol=3,
               handlelength=1, columnspacing=1.2)


def save(fig, name):
    for ext in ('png','pdf'):
        fig.savefig(OUT/(name+'.'+ext),dpi=165)
    plt.close(fig)


def estimable(m, metric):
    return (metric != 'T2_f1' or 'T' in m.split('_')[1]) and (metric != 'X_f1' or 'X' in m)


def accuracy(mode, common, table):
    fig, axes = plt.subplots(2, 3, figsize=(13.5,7.3))
    fig.subplots_adjust(left=.075,right=.976,top=.805,bottom=.112,wspace=.26,hspace=.50)
    layout(fig, 'Tree and event recovery', f'{DESCRIPTION[mode]}  ·  {len(common)} families completed by all 18 combinations')
    for ax,(metric,title) in zip(axes.flat,METRICS):
        for j,t in enumerate(TYPES):
            for i,m in enumerate(METHODS):
                if estimable(m,metric):
                    v = table[t,m,mode][metric]
                    if v != '':
                        ax.bar(i+(j-1)*.245,float(v)*(100 if metric=='root' else 1),
                               width=.221,color=COLORS[j],zorder=2)
                elif j==1:
                    ax.text(i, .025,'—',transform=ax.get_xaxis_transform(),ha='center',color='#62727c')
        ax.set_title(title,loc='left',fontsize=12,weight='bold',pad=7)
        if metric == 'rf':
            ax.set_ylim(0,max(.02,1.18*max(float(table[t,m,mode][metric]) for t in TYPES for m in METHODS)))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        else:
            ax.set_ylim(0,105 if metric=='root' else 1.04)
        base(ax)
    fig.text(.075,.023,'Arrows show the better direction. Dashes denote event types absent from a model. Event F1 pools exact event matches across families.',color='#435864',fontsize=9.5)
    save(fig,'accuracy-'+mode)


def resources(data, cohorts):
    fig,axes=plt.subplots(2,3,figsize=(13.5,7.5))
    fig.subplots_adjust(left=.075,right=.976,top=.813,bottom=.147,wspace=.29,hspace=.52)
    layout(fig,'Wall time per family','One thread per fit  ·  linear scales  ·  lower is better ↓')
    for j,mode in enumerate(MODES):
        families=set(cohorts[mode+'_full'])
        for col,(t,color) in enumerate(zip(TYPES,COLORS)):
            ax=axes[j,col]
            vals=[[float(r['wall']) for r in data if r['mode']==mode and r['family'] in families
                   and r['type']==t and r['method']==m] for m in METHODS]
            boxes=ax.boxplot(vals,positions=np.arange(6),patch_artist=True,showfliers=False,whis=1.5,widths=.53,
                    medianprops={'color':'#142d38','lw':1.4},boxprops={'edgecolor':color},
                    whiskerprops={'color':color},capprops={'color':color})
            for b in boxes['boxes']:
                b.set_facecolor(color);b.set_alpha(.65)
            peak=max(max(w.get_ydata()) for w in boxes['whiskers'])
            ax.set_ylim(0, max(.01,peak)*1.08)
            ax.set_title(f'{TYPE_NAME[t]}  ·  {"fixed" if mode=="controlled" else "fitted"}  ·  n = {len(families)}',fontsize=12,loc='left',weight='bold')
            ax.set_ylabel('Wall seconds ↓')
            base(ax)
    fig.text(.075,.030,'Whiskers extend to the last observation within 1.5 IQR. Axis limits use whiskers. All observations contribute to statistics. Each panel has its own scale.',fontsize=9.4,color='#435864')
    save(fig,'wall-time')


def main():
    with (OUT/'summary.csv').open() as f:
        table={(r['type'],r['method'],r['mode']):r for r in csv.DictReader(f)
               if r['scope']=='common18' and r['subset']=='full'}
    cohorts=json.loads((OUT/'cohorts.json').read_text())
    with gzip.open(OUT/'family_metrics.csv.gz','rt') as f:
        data=list(csv.DictReader(f))
    for mode in MODES:
        if cohorts[mode+'_full']:
            accuracy(mode,cohorts[mode+'_full'],table)
    if all(cohorts[m+'_full'] for m in MODES):
        resources(data,cohorts)


if __name__ == '__main__':
    main()
