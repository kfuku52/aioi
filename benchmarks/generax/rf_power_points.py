"""Point/95% CI counterparts to the verified RF-power family boxplots.

Use precisely the exported boxplot observations. The registered, stratified
family draws are shared across profiles, methods and metrics. This changes
the descriptive presentation, never inference, eligibility or paired contrasts.
"""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import platform
import statistics

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator

from latest_six_refresh import METHODS
from latest_six_boxplots import COLORS

ROOT=Path(__file__).resolve().parents[2]
LABELS=('GeneRax\nDL','GeneRax\nDTL','aioi\nDL','aioi\nDLX','aioi\nDTL','aioi\nDTLX')
KINDS=('D','T','T2','Lobs','X')


def read(path):return json.loads(path.read_text())


def rows(path):
    with path.open(newline='') as stream:return list(csv.DictReader(stream))


def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def key(row):
    return row['figure'],row['profile'],row.get('generator') or '',row['metric'],row['method']


def family_draws(families,strata,seed,draws):
    groups=defaultdict(list)
    for i,family in enumerate(families):groups[strata[family]].append(i)
    rng=np.random.default_rng(seed)
    return np.concatenate([rng.choice(indices,size=(draws,len(indices)),replace=True)
                           for _,indices in sorted(groups.items())],axis=1)


def estimates(values,indices):
    """One row per family, one column per displayed estimate; missing stays NaN."""
    valid=np.isfinite(values);weights=np.zeros((len(indices),len(values)),dtype=float)
    np.add.at(weights,(np.arange(len(indices))[:,None],indices),1.)
    sums=weights@np.where(valid,values,0.)
    counts=weights@valid.astype(float)
    boots=np.divide(sums,counts,out=np.full_like(sums,np.nan),where=counts>0)
    result=[]
    for j in range(values.shape[1]):
        vv=values[valid[:,j],j];bb=boots[np.isfinite(boots[:,j]),j]
        result.append(dict(n=len(vv),mean=float(vv.mean()) if len(vv) else None,
            ci95=np.quantile(bb,[.025,.975]).tolist() if len(bb) else None,
            valid_bootstrap=len(bb)))
    return result


def collect(source):
    names=('protocol.json','verification.json','summary.json','quantitative-validation.json',
           'family-metrics.csv','boxplot-values.csv','box-statistics.json','bootstrap.json')
    inputs={name:sha(source/name) for name in names}
    assert read(source/'verification.json')['status']=='passed'
    assert read(source/'quantitative-validation.json')['status']=='passed'
    registered=read(source/'bootstrap.json');families=registered['family_order']
    assert len(families)==len(set(families))==120
    strata={}
    for r in rows(source/'family-metrics.csv'):
        label=(r['generator'],r['regime'])
        if r['family'] in strata:assert strata[r['family']]==label
        strata[r['family']]=label
    indices=family_draws(families,strata,registered['seed'],registered['draws'])
    assert digest(indices.tolist())==registered['indices_sha256'], 'Registered family draws differ'
    template=read(source/'box-statistics.json');keys=[key(r) for r in template]
    assert len(keys)==len(set(keys))==420
    columns={k:i for i,k in enumerate(keys)};family_index={f:i for i,f in enumerate(families)}
    values=np.full((len(families),len(keys)),np.nan);seen=set()
    observations=rows(source/'boxplot-values.csv')
    for r in observations:
        i,j=family_index[r['family']],columns[key(r)]
        assert (i,j) not in seen;seen.add((i,j));v=float(r['value']);assert np.isfinite(v)
        values[i,j]=v
    result=estimates(values,indices)
    # Independent indexed resampling checks every interval against the weighted
    # calculation, including event subsets whose bootstrap denominators vary.
    maximum=0.
    for j,(t,r) in enumerate(zip(template,result)):
        assert r['n']==t['n']
        vv=values[np.isfinite(values[:,j]),j]
        if not len(vv):assert r['mean'] is None and r['ci95'] is None;continue
        assert np.isclose(r['mean'],statistics.fmean(vv),atol=1e-12,rtol=1e-12)
        sampled=values[indices,j];valid=np.isfinite(sampled);nn=valid.sum(axis=1)
        means=np.divide(np.where(valid,sampled,0.).sum(axis=1),nn,
                        out=np.full(len(indices),np.nan),where=nn>0)
        other=np.quantile(means[np.isfinite(means)],[.025,.975])
        error=float(np.max(np.abs(other-r['ci95'])));maximum=max(maximum,error)
        assert error<1e-10 and int(sum(nn>0))==r['valid_bootstrap']
    stats=[dict(figure=k[0],profile=k[1],generator=k[2] or None,metric=k[3],method=k[4],**r)
           for k,r in zip(keys,result)]
    proof=dict(status='passed',source_values=len(observations),summary_groups=len(stats),
        independent_mean_checks=sum(r['n']>0 for r in result),
        independent_interval_checks=sum(r['n']>0 for r in result),
        maximum_independent_CI_error=maximum,registered_draw_indices_sha256=digest(indices.tolist()),
        seed=registered['seed'],draws=registered['draws'],source_sha256=inputs,
        same_family_draws_across_profiles_methods_and_metrics=True,
        resampling='120 families, stratified by generator/regime; eligible values averaged within each draw',
        estimator='unweighted arithmetic mean of the exact family observations used in the boxplots',
        event_estimator='macro family F1/precision/recall, not pooled-event micro ratios',
        runtime_estimator='mean across families of each family median of three whole-command times',
        intervals='unadjusted marginal 95% percentile bootstrap CIs; not SD or SEM',
        individual_observations_displayed=False,inference_rerun=False)
    return stats,proof


def axis_limits(stats,metric,percent=False):
    bounds=[x for s in stats if s['metric']==metric and s['ci95'] for x in (*s['ci95'],s['mean'])]
    if not bounds:return (0.,1.)
    low,high=min(bounds),max(bounds)
    if metric=='selectivity':low=min(low,0.);high=max(high,0.)
    if metric=='wall':low=0.
    pad=max((high-low)*.10,.005 if percent else .025)
    if metric=='wall':return 0.,high+pad
    return max(-.025,low-pad) if percent else low-pad, min(1.025,high+pad) if percent else high+pad


def render(source,output,figures):
    stats,proof=collect(source);index={key(s):s for s in stats}
    output.mkdir(parents=True,exist_ok=True);figures.mkdir(parents=True,exist_ok=True)
    protocol=read(source/'protocol.json');axes_record=[];files=[]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    def panel(ax,figure,profile,metric,title,direction='up',percent=False,generator=None):
        selected=[index[figure,profile,generator or '',metric,m] for m in METHODS]
        limits=axis_limits(stats,metric,percent)
        for i,(s,color) in enumerate(zip(selected,COLORS),1):
            if s['mean'] is None:
                ax.text(i,.5,'N/A',transform=ax.get_xaxis_transform(),ha='center',color='#59616C',fontsize=9)
                continue
            lo,hi=s['ci95'];mean=s['mean']
            reference=metric=='selectivity' and s['method']=='aioi_DTL'
            if reference:color='#697586'
            # Draw the actual asymmetric interval independently of its estimate.
            ax.vlines(i,lo,hi,color=color,linewidth=1.8,zorder=3)
            ax.hlines([lo,hi],i-.10,i+.10,color=color,linewidth=1.5,zorder=3)
            ax.plot(i,mean,'s' if reference else 'o',color=color,markerfacecolor='white' if reference else color,
                markersize=6.5,markeredgecolor='#253545',markeredgewidth=.65,zorder=4)
            if reference:
                ax.annotate('reference\n(0 by definition)',xy=(i,mean),xytext=(0,10),textcoords='offset points',
                    ha='center',va='bottom',fontsize=8,color='#59616C')
            assert limits[0]<=min(lo,mean)<=max(hi,mean)<=limits[1]
        labels=('GRax\nDL','GRax\nDTL',*LABELS[2:]) if figure.endswith('-events') or figure=='event-counts' else LABELS
        ax.set_xlim(.4,6.6);ax.set_ylim(*limits);ax.set_xticks(range(1,7),[name+'\nn='+str(s['n']) for name,s in zip(labels,selected)],fontsize=8.5)
        ax.set_title(title,loc='left',weight='bold',fontsize=11,pad=9)
        ax.set_ylabel('Higher is better ↑' if direction=='up' else 'Lower is better ↓',fontsize=9.5)
        ax.grid(axis='y',color='#DEE2E6',linewidth=.7);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        if percent:ax.yaxis.set_major_formatter(PercentFormatter(1.))
        else:ax.ticklabel_format(axis='y',style='plain',useOffset=False)
        if metric=='selectivity':ax.axhline(0,color='#394454',linewidth=.8)
        axes_record.append(dict(figure=figure,profile=profile,generator=generator,metric=metric,
            limits=list(limits),scale=ax.get_yscale(),all_intervals_visible=True,
            summary_points=sum(s['mean'] is not None for s in selected),individual_points=0))
    def save(fig,name):
        stem='rf-power-20261027-v1-point-'+name
        for ext in ('png','svg'):
            path=figures/(stem+'.'+ext);fig.savefig(path,dpi=180,facecolor='white');files.append(path.name)
        plt.close(fig)
    def footer(fig,extra,left=.065):
        fig.text(left,.025,'Point = family mean; error bar = 95% CI from 10,000 stratified, paired family bootstrap draws.\n'
            'Same observations as the boxplots; all values retained. No individual-family points. '+extra,
            fontsize=9.1,color='#364152',linespacing=1.5)
    fig,axes=plt.subplots(2,2,figsize=(14,10));fig.subplots_adjust(left=.075,right=.985,bottom=.16,top=.88,wspace=.24,hspace=.58)
    for i,profile in enumerate(('challenging','moderate')):
        sites=protocol['initial_NJ_only_selection'][profile]['sites']
        panel(axes[i,0],'RF',profile,'RF',f'{profile.title()} · {sites} sites · normalized RF','down',True)
        panel(axes[i,1],'RF',profile,'raw_RF',f'{profile.title()} · {sites} sites · raw RF','down')
    fig.suptitle('Gene-tree accuracy · family mean and 95% CI',fontsize=18,weight='bold',y=.97)
    fig.text(.075,.917,'120 independent families per profile; same families across both profiles and all six methods.',fontsize=11,color='#364152')
    footer(fig,'Accuracy uses prespecified repetition 0; paired-difference intervals are in the original report.')
    save(fig,'rf')
    for profile in ('challenging','moderate'):
        fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.32,hspace=.63)
        specs=[('T2_F1','Transfer F1 · true T2 > 0','up',True),('D_recall','Duplication recall · true D > 0','up',True),('X_recall','X recall · true X > 0','up',True),('selectivity','Low-DCS removal selectivity (×10⁻³)','up',False),('wall','Whole-command wall time (s)','down',False),('RF','Normalized unrooted RF error','down',True)]
        for ax,(metric,title,direction,percent) in zip(axes.flat,specs):panel(ax,profile,profile,metric,title,direction,percent)
        sites=protocol['initial_NJ_only_selection'][profile]['sites']
        fig.suptitle(f'aioi 0.1.24-dev / GeneRax 2.1.3 · {profile} · {sites} sites',fontsize=17,weight='bold',y=.97)
        fig.text(.065,.91,'Family means and 95% CIs · 120 matched families · one fixed DTLX configuration · fresh Linux measurements.',fontsize=11,color='#364152')
        footer(fig,'Two profiles are paired.\nF1 / recall use common truth-positive subsets; precision remains undefined without predictions. Runtime inputs: family medians of 3 runs.')
        save(fig,profile)
        fig,axes=plt.subplots(4,5,figsize=(22,17));fig.subplots_adjust(left=.05,right=.99,bottom=.105,top=.91,wspace=.36,hspace=.72)
        for j,metric in enumerate(('F1','precision','recall','FP')):
            for i,kind in enumerate(KINDS):
                panel(axes[j,i],profile+'-events',profile,kind+'_'+metric,kind+' · '+('FP / family' if metric=='FP' else metric),'down' if metric=='FP' else 'up',metric!='FP')
        fig.suptitle(f'Event precision, recall and false positives · {profile} · mean and 95% CI',fontsize=19,weight='bold',y=.97)
        fig.text(.05,.94,'GRax = GeneRax. F1 / recall: common truth-positive families. Precision: families with predictions; undefined values remain missing.',fontsize=11)
        footer(fig,'GRax = GeneRax.\nD = strict duplication; T2 requires both sides observed and direction; Lobs = observable loss frontier; X = observable channel block.',.05)
        save(fig,profile+'-events')
    fig,axes=plt.subplots(2,2,figsize=(14,10));fig.subplots_adjust(left=.075,right=.985,bottom=.16,top=.88,wspace=.24,hspace=.58)
    for i,profile in enumerate(('challenging','moderate')):
        for j,generator in enumerate(protocol['registered_design']['generators']):
            panel(axes[i,j],'generator-sensitivity',profile,'RF',profile.title()+' · '+generator.replace('_',' '),'down',True,generator)
    fig.suptitle('Generator sensitivity · family mean and 95% CI',fontsize=18,weight='bold',y=.97)
    fig.text(.075,.917,'60 independent families per generator; both profiles share the same genealogies.',fontsize=11,color='#364152')
    footer(fig,'Each generator contains all six generating regimes equally; these are strata of the 120-family study.')
    save(fig,'generator')
    fig,axes=plt.subplots(2,5,figsize=(22,10));fig.subplots_adjust(left=.05,right=.99,bottom=.16,top=.88,wspace=.36,hspace=.62)
    for i,profile in enumerate(('challenging','moderate')):
        for j,kind in enumerate(KINDS):panel(axes[i,j],'event-counts',profile,kind+'_count_absolute_error',profile.title()+' · '+kind+' count error','down')
    fig.suptitle('Absolute event-count error · family mean and 95% CI',fontsize=18,weight='bold',y=.97)
    footer(fig,'GRax = GeneRax.\nMean absolute difference between inferred and true observable-event counts; full extinct histories are not scored as observable events.',.05)
    save(fig,'counts')
    assert len(axes_record)==70 and len(files)==14
    assert all(sha(source/name)==h for name,h in proof['source_sha256'].items()), 'Source changed during rendering'
    dump(output/'point-estimates.json',stats)
    with (output/'point-estimates.csv').open('w',newline='') as stream:
        fields=['figure','profile','generator','metric','method','n','mean','lower95','upper95','valid_bootstrap']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for s in stats:
            r={k:v for k,v in s.items() if k!='ci95'};r.update(lower95=s['ci95'][0] if s['ci95'] else None,upper95=s['ci95'][1] if s['ci95'] else None);writer.writerow(r)
    dump(output/'axis-ranges.json',axes_record)
    proof.update(renderer_sha256=sha(Path(__file__)),renderer_platform=platform.platform(),
        matplotlib_version=matplotlib.__version__,numpy_version=np.__version__,
        figures={name:sha(figures/name) for name in files},axes=len(axes_record),
        wall_time_linear_from_zero=all(a['scale']=='linear' and a['limits'][0]==0 for a in axes_record if a['metric']=='wall'),
        all_intervals_visible=all(a['all_intervals_visible'] for a in axes_record),
        selectivity_reference='aioi DTL; zero by construction, not a performance estimate')
    dump(output/'validation.json',proof)
    print(dict(status='passed',figures=7,summary_groups=len(stats),source_values=proof['source_values'],CI_error=proof['maximum_independent_CI_error']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,default=ROOT/'docs/validation/rf-power-20261027-v1')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--figures',type=Path,default=ROOT/'docs/figures')
    args=parser.parse_args();source=args.directory.resolve()
    render(source,args.output.resolve() if args.output else source/'pointplots',args.figures.resolve())
