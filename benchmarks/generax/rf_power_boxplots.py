"""Render verified RF-power results; full statistics, whisker-only display range."""
import argparse
from collections import defaultdict
import csv
import json
import platform
from pathlib import Path
import statistics

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter, MaxNLocator

from latest_six_refresh import METHODS
from latest_six_boxplots import COLORS, whisker_limits

LABELS=('GeneRax\nDL','GeneRax\nDTL','aioi\nDL','aioi\nDLX','aioi\nDTL','aioi\nDTLX')
KINDS=('D','T','T2','Lobs','X')


def read(path):return json.loads(path.read_text())


def rows(path):
    with path.open(newline='') as stream:return list(csv.DictReader(stream))


def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def render(base):
    out=base/'analysis';summary=read(out/'summary.json');protocol=read(base/'protocol.json');data=rows(out/'family-metrics.csv')
    if summary['audit']['status']!='passed':raise ValueError('Audit must pass before rendering')
    figures=out/'figures';figures.mkdir(exist_ok=True);stats=[];values_export=[];axes_export=[]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    def samples(profile,metric,positive=None,generator=None):
        result=[]
        for method in METHODS:
            rr=[r for r in data if r['profile']==profile and r['method']==method and (generator is None or r['generator']==generator)]
            rr=[r for r in rr if (r['common_accuracy']=='True' if metric not in ('wall','cpu','peak_MiB') else r['timed_repetitions']=='3')]
            rr=[r for r in rr if r.get(metric,'')!='' and (positive is None or float(r[positive+'_true_events'])>0)]
            result.append([(r['family'],float(r[metric])*(1000 if metric=='selectivity' else 1.)) for r in rr])
        return result
    def panel(ax,figure,profile,metric,title,direction='up',percent=False,positive=None,integer=False,generator=None):
        paired=samples(profile,metric,positive,generator);values=[[v for _,v in rr] for rr in paired]
        generators=protocol['registered_design']['generators'] if generator else [None]
        shared=[[x[1] for x in rr] for profile_name in ('challenging','moderate') for g in generators for rr in samples(profile_name,metric,positive,g)]
        limits=whisker_limits(shared,percent=percent,integer=integer,zero=metric=='selectivity')
        if metric in ('wall','cpu','peak_MiB'):limits=(0.,limits[1])
        for index,(method,color,rr,v) in enumerate(zip(METHODS,COLORS,paired,values)):
            if v:
                artists=ax.boxplot([v],positions=[index+1],widths=.56,patch_artist=True,showfliers=False,whis=1.5,manage_ticks=False,
                    boxprops=dict(facecolor=color,alpha=.72,edgecolor='#303845'),medianprops=dict(color='#17212C',linewidth=1.7),
                    whiskerprops=dict(color='#586270'),capprops=dict(color='#586270'))
                assert not artists['fliers']
                s=boxplot_stats(v,whis=1.5)[0]
                stats.append(dict(figure=figure,profile=profile,generator=generator,metric=metric,method=method,n=len(v),q1=float(s['q1']),median=float(s['med']),q3=float(s['q3']),whislo=float(s['whislo']),whishi=float(s['whishi']),hidden_fliers=len(s['fliers'])))
            else:
                ax.text(index+1,.5,'N/A',transform=ax.get_xaxis_transform(),ha='center',color='#59616C')
                stats.append(dict(figure=figure,profile=profile,generator=generator,metric=metric,method=method,n=0))
            values_export.extend(dict(figure=figure,profile=profile,generator=generator,metric=metric,method=method,family=fid,value=value) for fid,value in rr)
        labels=('GRax\nDL','GRax\nDTL',*LABELS[2:]) if figure.endswith('-events') or figure=='event-counts' else LABELS
        ax.set_xlim(.4,6.6);ax.set_ylim(*limits);ax.set_xticks(range(1,7),[label+'\nn='+str(len(v)) for label,v in zip(labels,values)],fontsize=8.3)
        ax.set_title(title,loc='left',weight='bold',fontsize=11,pad=9)
        ax.set_ylabel('Higher is better ↑' if direction=='up' else 'Lower is better ↓',fontsize=9.5)
        ax.grid(axis='y',color='#DEE2E6',linewidth=.7);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
        if percent:ax.yaxis.set_major_formatter(PercentFormatter(1.))
        if integer:ax.yaxis.set_major_locator(MaxNLocator(integer=True,nbins=5))
        if metric=='selectivity':ax.axhline(0,color='#394454',linewidth=.8)
        if metric=='selectivity' and values and all(v and np.quantile(v,.25)==np.quantile(v,.5)==np.quantile(v,.75)==0 for v in values):
            ax.text(.035,.95,'Q1 = median = Q3 = 0 for all methods.\nNonzero values are hidden outliers; full values in CSV.',
                transform=ax.transAxes,va='top',fontsize=8.8,color='#364152',linespacing=1.5)
        assert not ax.collections and all(line.get_marker() in (None,'None','','_','|') for line in ax.lines)
        axes_export.append(dict(figure=figure,profile=profile,generator=generator,metric=metric,limits=list(limits),scale=ax.get_yscale(),points=0,outliers_visible=False))
    def save(fig,name):
        for ext in ('png','svg'):fig.savefig(figures/(name+'.'+ext),dpi=180,facecolor='white')
        plt.close(fig)
    def footer(fig,text,left=.065):
        fig.text(left,.025,'Median / middle 50%; whiskers = 1.5×IQR. Individual points and outliers hidden; axes use visible whiskers.\n'+text,fontsize=9.2,linespacing=1.5,color='#364152')
    fig,axes=plt.subplots(2,2,figsize=(14,10));fig.subplots_adjust(left=.075,right=.985,bottom=.15,top=.88,wspace=.23,hspace=.58)
    for row,profile in enumerate(('challenging','moderate')):
        sites=protocol['initial_NJ_only_selection'][profile]['sites'];n=summary['profiles'][profile]['common_families']
        panel(axes[row,0],'RF',profile,'RF',f'{profile.title()} · {sites} sites · normalized RF','down',True)
        panel(axes[row,1],'RF',profile,'raw_RF',f'{profile.title()} · {sites} sites · raw RF','down',integer=True)
    fig.suptitle('Gene-tree accuracy · 120 independent families per profile',fontsize=18,weight='bold',y=.97)
    fig.text(.075,.917,'Same families and inputs for all six methods; one DTLX configuration. Accuracy uses prespecified repetition 0.',fontsize=11,color='#364152')
    footer(fig,'Both profiles use the same 120 genealogies. Separate paired bootstrap intervals are in the report; boxes are family distributions.')
    save(fig,'rf-power-20261027-v1-rf')
    for profile in ('challenging','moderate'):
        fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.32,hspace=.63)
        specs=[('T2_F1','Transfer F1 · true T2 > 0','up',True,'T2'),('D_recall','Duplication recall · true D > 0','up',True,'D'),('X_recall','X recall · true X > 0','up',True,'X'),('selectivity','Low-DCS removal selectivity (×10⁻³)','up',False,None),('wall','Whole-command wall time (s)','down',False,None),('RF','Normalized unrooted RF error','down',True,None)]
        for ax,(metric,title,direction,percent,positive) in zip(axes.flat,specs):panel(ax,profile,profile,metric,title,direction,percent,positive)
        part=summary['profiles'][profile];n=part['common_families']
        fig.suptitle(f'aioi 0.1.24-dev / GeneRax 2.1.3 · {profile} · common n={n}/120',fontsize=17,weight='bold',y=.97)
        fig.text(.065,.91,'Fresh Linux results · 1 allocated CPU per family · 120 s process ceiling · median of 3 runs for timing.',fontsize=11,color='#364152')
        footer(fig,'Selectivity = Cov(removed duplication, −DCS) vs aioi DTL; no-D/constant-DCS families retained as zero.\nF1 / recall use common truth-positive families (n on each box); runtime includes failed attempts. Two profiles are paired.')
        save(fig,'rf-power-20261027-v1-'+profile)
        fig,axes=plt.subplots(4,5,figsize=(22,17));fig.subplots_adjust(left=.05,right=.99,bottom=.10,top=.91,wspace=.36,hspace=.72)
        for j,metric in enumerate(('F1','precision','recall','FP')):
            for i,kind in enumerate(KINDS):
                panel(axes[j,i],profile+'-events',profile,kind+'_'+metric,kind+' · '+metric,'down' if metric=='FP' else 'up',metric!='FP',kind if metric in ('F1','recall') else None,metric=='FP')
        fig.suptitle(f'Event precision, recall and false positives · {profile}',fontsize=19,weight='bold',y=.97)
        fig.text(.05,.94,'GRax = GeneRax. F1 / recall: common truth-positive families. Precision: predictions present; undefined values remain missing.',fontsize=11)
        footer(fig,'D = strict duplication; T includes recipient-only transfers; T2 requires both sides observed and correct direction.\nLobs = observable loss frontier, not physical losses; X = observable channel block. Full counts and candidate FPR/accuracy are in CSV.',.05)
        save(fig,'rf-power-20261027-v1-'+profile+'-events')
    fig,axes=plt.subplots(2,2,figsize=(14,10));fig.subplots_adjust(left=.075,right=.985,bottom=.15,top=.88,wspace=.23,hspace=.58)
    for row,profile in enumerate(('challenging','moderate')):
        for col,generator in enumerate(protocol['registered_design']['generators']):
            panel(axes[row,col],'generator-sensitivity',profile,'RF',profile.title()+' · '+generator.replace('_',' '),'down',True,generator=generator)
    fig.suptitle('Generator sensitivity · 60 independent families per generator',fontsize=18,weight='bold',y=.97)
    footer(fig,'Each generator contains all six generating regimes equally. These are strata of the 120-family study, not additional independent cohorts.')
    save(fig,'rf-power-20261027-v1-generator')
    fig,axes=plt.subplots(2,5,figsize=(22,10));fig.subplots_adjust(left=.05,right=.99,bottom=.15,top=.88,wspace=.36,hspace=.62)
    for row,profile in enumerate(('challenging','moderate')):
        for col,kind in enumerate(KINDS):
            panel(axes[row,col],'event-counts',profile,kind+'_count_absolute_error',profile.title()+' · '+kind+' count error','down',integer=True)
    fig.suptitle('Absolute event-count error · all common families',fontsize=18,weight='bold',y=.97)
    footer(fig,'GRax = GeneRax. Absolute difference between inferred and true observable-event counts per family; lower is better.\nFull extinct/unobserved histories are marginalized and are not scored as observable Lobs/D/T/X events.',.05)
    save(fig,'rf-power-20261027-v1-counts')
    dump(out/'box-statistics.json',stats);dump(out/'axis-ranges.json',axes_export)
    with (out/'boxplot-values.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(values_export[0]) if values_export else ['figure','profile','generator','metric','method','family','value']);writer.writeheader();writer.writerows(values_export)
    dump(out/'figure-qa.json',dict(status='passed',figures=7,axes=len(axes_export),points=0,outliers_visible=False,wall_time_linear_from_zero=all(a['scale']=='linear' and a['limits'][0]==0 for a in axes_export if a['metric']=='wall'),renderer_platform=platform.platform(),matplotlib_version=matplotlib.__version__,numpy_version=np.__version__,renderer_sha256=__import__('hashlib').sha256(Path(__file__).read_bytes()).hexdigest(),summary_sha256=__import__('hashlib').sha256((out/'summary.json').read_bytes()).hexdigest()))
    print(dict(figures=7,axes=len(axes_export),family_rows=len(data)),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args();render(args.directory.resolve())
