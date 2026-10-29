"""Absolute DCS summaries replacing relative removal in the current main figures.

Reconciliation D nodes belong to H for X models. Final-G species-overlap
candidates are an explicitly separate, identically defined cross-method view.
No inference rerun; family bootstrap matches the registered original draws.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import statistics

import dendropy
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter,MaxNLocator
from matplotlib.cbook import boxplot_stats

from rf_power_points import ROOT,METHODS,COLORS,LABELS,read,rows,dump,sha,digest,family_draws
from trees import parse
from trees import summary as tree_summary
from rf_power_dcs_inputs import reconciled_G
from latest_six_boxplots import whisker_limits


def csv_write(path,records):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)


def G_confidences(text,mapping):
    nodes,root=parse(text);values=[]
    def visit(i):
        n=nodes[i]
        if not n['children']:return {mapping[n['label']]}
        assert len(n['children'])==2
        a,b=map(visit,n['children']);values.append(len(a&b)/len(a|b));return a|b
    visit(root)
    # Independent parser and traversal, including root orientation.
    tree=dendropy.Tree.get(data=text,schema='newick',rooting='force-rooted',preserve_underscores=True)
    sets={};other=[]
    for n in tree.postorder_node_iter():
        if n.is_leaf():sets[n]={mapping[n.taxon.label]};continue
        a,b=(sets[c] for c in n.child_nodes());other.append(len(a&b)/len(a|b));sets[n]=a|b
    assert sorted(values)==sorted(other)
    return [c for c in values if c>0]


def ratio_estimate(numerator,denominator,indices):
    point=float(numerator.sum()/denominator.sum()) if denominator.sum()>0 else None
    den=denominator[indices].sum(axis=1)
    boot=np.divide(numerator[indices].sum(axis=1),den,out=np.full(len(indices),np.nan),where=den>0)
    good=boot[np.isfinite(boot)]
    return dict(mean=point,ci95=np.quantile(good,[.025,.975]).tolist() if len(good) else None,valid_bootstrap=len(good))


def collect(base,source,output):
    provenance=read(source/'analysis-provenance.json');parsed=base/'shirokane/parsed.json'
    raw_path=base/'shirokane/confirmation/execution/results.json';G_path=base/'shirokane/final-G-dcs-inputs-rooted-verified.json.gz'
    assert sha(parsed)==provenance['parsed_sha256'] and sha(raw_path)==provenance['results_sha256']
    first={(r['dataset'],r['method']):r for r in read(parsed) if r['repetition']==0}
    inventories={(r['dataset'],r['method']):r['inventory'] for r in read(raw_path) if r['repetition']==0}
    pack=json.loads(gzip.decompress(G_path.read_bytes()))
    assert pack['source_results_sha256']==provenance['results_sha256']
    data={(r['dataset'],r['method']):r for r in pack['rows']};assert len(data)==len(first)==1440
    manifest=read(base/'confirmation/input-sha256.json');family_records=[];root_checks=root_changes=0
    for k,r in first.items():
        g=data[k];relative='aioi.gene_tree.nwk' if r['method'].startswith('aioi') else 'generax/results/family/geneTree.newick'
        assert digest_g(g['G_newick'])==g['G_sha256']==inventories[k][relative]
        rel='data/'+r['family'].split(':',1)[1]+'/'+r['profile']+'/mapping.tsv';mapping=base/'confirmation'/rel
        assert sha(mapping)==manifest[rel]
        mapped=dict(line.split() for line in mapping.read_text().splitlines()[1:]);assert mapped==g['mapping']
        dc=[]
        for d in r['duplications']:
            a,b=({mapped[x] for x in c} for c in d['signature']);c=len(a&b)/len(a|b)
            assert abs(c-d['confidence'])<1e-15;dc.append(c)
        final_G=g['G_newick']
        if r['method'].startswith('GeneRax'):
            assert digest_g(g['XML'])==g['XML_sha256']==inventories[k]['generax/reconciliations/family_reconciliated.xml']
            final_G=reconciled_G(g['XML']);assert final_G==g['G_reconciled_newick']
            a,b=tree_summary(parse(g['G_newick'])),tree_summary(parse(final_G))
            assert a[0]==b[0] and a[2]==b[2]
            root_checks+=1;root_changes+=a[1]!=b[1]
        gc=G_confidences(final_G,mapped)
        assert bool(gc)==(len(set(mapped.values()))<len(mapped))
        assert r['events']['D']['predicted_events']==len(dc)
        family_records.append(dict(dataset=r['dataset'],family=r['family'],method=r['method'],profile=r['profile'],generator=r['generator'],regime=r['regime'],
            D_nodes=len(dc),DCS_sum=sum(dc),DCS_family=statistics.fmean(dc) if dc else None,
            G_SO_nodes=len(gc),G_SO_DCS_sum=sum(gc),G_SO_DCS_family=statistics.fmean(gc) if gc else None,
            D_TP=r['events']['D']['TP'],D_FP=r['events']['D']['FP'],D_FN=r['events']['D']['FN']))
    registered=read(source/'bootstrap.json');families=registered['family_order'];family_index={f:i for i,f in enumerate(families)}
    strata={r['family']:(r['generator'],r['regime']) for r in family_records}
    ix=family_draws(families,strata,registered['seed'],registered['draws']);assert digest(ix.tolist())==registered['indices_sha256']
    lookup={(r['family'],r['profile'],r['method']):r for r in family_records};stats=[];summary={};maximum_CI_error=0.
    weights=np.zeros((len(ix),len(families)),dtype=float)
    np.add.at(weights,(np.arange(len(ix))[:,None],ix),1.)
    for profile in ('challenging','moderate'):
        common={f for f in families if all(lookup[f,profile,m]['D_nodes']>0 for m in METHODS)}
        G_common={f for f in families if all(lookup[f,profile,m]['G_SO_nodes']>0 for m in METHODS)}
        for m in METHODS:
            assert {f for f in families if lookup[f,profile,m]['G_SO_nodes']>0}==G_common
        summary[profile]=dict(cohort_families=120,common_D_positive_families=len(common),G_SO_positive_families=len(G_common),
            common_D_positive_ids=sorted(common),G_SO_positive_ids=sorted(G_common),methods={})
        for m in METHODS:
            rr=[lookup[f,profile,m] for f in families]
            nD=np.array([r['D_nodes'] for r in rr],float);sumD=np.array([r['DCS_sum'] for r in rr]);
            familyD=np.array([r['DCS_family'] if r['DCS_family'] is not None else 0. for r in rr])
            hasD=(nD>0).astype(float);matched=np.array([f in common for f in families],float)
            nG=np.array([r['G_SO_nodes'] for r in rr],float);sumG=np.array([r['G_SO_DCS_sum'] for r in rr])
            familyG=np.array([r['G_SO_DCS_family'] if r['G_SO_DCS_family'] is not None else 0. for r in rr]);hasG=(nG>0).astype(float)
            tp=np.array([r['D_TP'] for r in rr],float);fp=np.array([r['D_FP'] for r in rr],float);fn=np.array([r['D_FN'] for r in rr],float)
            metrics=dict(DCS=(familyD*matched,matched),DCS_own=(familyD*hasD,hasD),DCS_pooled=(sumD,nD),
                DCS_G=(familyG*hasG,hasG),DCS_G_pooled=(sumG,nG),D_count=(nD,np.ones(120)),D_precision=(tp,tp+fp),D_recall=(tp,tp+fn))
            mm={}
            for metric,(num,den) in metrics.items():
                result=ratio_estimate(num,den,ix)
                # Independent frequency-weighted reconstruction of all intervals.
                den2=weights@den
                boot2=np.divide(weights@num,den2,out=np.full(len(ix),np.nan),where=den2>0)
                valid2=boot2[np.isfinite(boot2)]
                if result['ci95']:
                    error=float(np.max(np.abs(np.quantile(valid2,[.025,.975])-result['ci95'])))
                    maximum_CI_error=max(maximum_CI_error,error);assert error<1e-12
                n=int(sum(matched)) if metric=='DCS' else int(sum(hasD)) if metric=='DCS_own' else int(sum(hasG)) if metric=='DCS_G' else 120
                stat=dict(profile=profile,metric=metric,method=m,n=n,**result);stats.append(stat);mm[metric]=result
                # Scalar aggregate check (independent of NumPy's reduction).
                scalar=statistics.fsum(map(float,num))/statistics.fsum(map(float,den)) if sum(den) else None
                assert scalar is None or abs(scalar-result['mean'])<1e-12
            mm.update(D_nodes=int(nD.sum()),D_positive_families=int(sum(hasD)),D_zero_families=int(sum(nD==0)),G_SO_nodes=int(nG.sum()))
            summary[profile]['methods'][m]=mm
    assert len(stats)==96
    assert root_checks==pack['GeneRax_rooted_G_checks']==480 and root_changes==pack['GeneRax_root_changes']
    output.mkdir(parents=True,exist_ok=True);csv_write(output/'family-metrics.csv',family_records)
    dump(output/'summary.json',summary);dump(output/'point-estimates.json',stats)
    csv_write(output/'point-estimates.csv',[dict(profile=r['profile'],metric=r['metric'],method=r['method'],n=r['n'],mean=r['mean'],lower95=r['ci95'][0] if r['ci95'] else None,upper95=r['ci95'][1] if r['ci95'] else None,valid_bootstrap=r['valid_bootstrap']) for r in stats])
    proof=dict(status='passed',inference_rerun=False,exploratory_metric_update=True,parsed_sha256=sha(parsed),results_sha256=sha(raw_path),G_pack_sha256=sha(G_path),
        family_rows=1440,G_output_inventories_verified=1440,independent_G_parser_checks=1440,D_node_confidences_recomputed=sum(r['D_nodes'] for r in family_records),
        registered_draw_indices_sha256=digest(ix.tolist()),draws=registered['draws'],seed=registered['seed'],
        D_scope='Reported duplication events; H for DLX/DTLX, G otherwise',
        main_DCS='Mean within family, then equal-weight average over the common all-six-D-positive families; missing never zero',
        G_scope='Final estimated G, using reported reconciliation root: all internal nodes with positive species-set Jaccard; not reconciliation D labels',
        GeneRax_root_checks=root_checks,GeneRax_root_changes=root_changes,unrooted_G_topologies_unchanged=True,
        G_exporter_sha256=pack['exporter_sha256'],GeneRax_XML_inventories_verified=root_checks,
        G_family_eligibility='Observed multi-copy families defined from the input mapping, identical across all methods',
        common_subset_limit='D-positive eligibility depends on model outputs; descriptive conditional comparison, not all-family inference accuracy',
        support_vs_accuracy='Greater DCS means greater species overlap, not guaranteed higher D precision/recall',
        paired_profiles_and_family_bootstrap=True,independently_checked_CIs=96,maximum_independent_CI_error=maximum_CI_error,
        script_sha256=sha(Path(__file__)))
    return stats,summary,proof


def digest_g(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


def render(stats,summary,proof,source,output,figures):
    index={(r['profile'],r['metric'],r['method']):r for r in stats}
    old=read(source/'pointplots/point-estimates.json');old_axes=read(source/'pointplots/axis-ranges.json');files=[];axes_meta=[]
    original_boxes=rows(source/'boxplot-values.csv');family_data=rows(output/'family-metrics.csv');box_records=[]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    def panel(ax,profile,metric,title,direction='up',percent=False):
        if metric in ('T2_F1','D_recall_old','X_recall','wall','RF'):
            key='D_recall' if metric=='D_recall_old' else metric
            use=[next(r for r in old if r['figure']==profile and r['profile']==profile and r['metric']==key and r['method']==m) for m in METHODS]
            peers=[r for r in old if r['figure'] in ('challenging','moderate') and r['metric']==key]
        else:
            use=[index[profile,metric,m] for m in METHODS];peers=[r for r in stats if r['metric']==metric]
        limits_values=[v for r in peers if r['ci95'] for v in (*r['ci95'],r['mean'])]
        low,high=min(limits_values),max(limits_values);pad=max((high-low)*.12,.01 if percent else .03)
        limits=(0.,high+pad) if metric=='wall' else (max(-.02,low-pad),min(1.02,high+pad)) if percent else (low-pad,high+pad)
        if metric in ('T2_F1','D_recall_old','X_recall','wall','RF'):
            limits=next(a['limits'] for a in old_axes if a['figure']==profile and a['profile']==profile and a['metric']==key)
        for i,(r,c) in enumerate(zip(use,COLORS),1):
            if r['mean'] is None:ax.text(i,.5,'N/A',ha='center',transform=ax.get_xaxis_transform());continue
            lo,hi=r['ci95'];assert limits[0]<=lo<=hi<=limits[1]
            ax.vlines(i,lo,hi,color=c,linewidth=1.8);ax.hlines([lo,hi],i-.10,i+.10,color=c,linewidth=1.5)
            ax.plot(i,r['mean'],'o',color=c,markersize=6.5,markeredgecolor='#253545',markeredgewidth=.65)
        ax.set_xlim(.4,6.6);ax.set_ylim(*limits);ax.set_xticks(range(1,7),[label+'\nn='+str(r['n']) for label,r in zip(LABELS,use)],fontsize=8.5)
        ax.set_title(title,loc='left',weight='bold',fontsize=11,pad=9)
        ax.set_ylabel('Greater species overlap ↑' if metric.startswith('DCS') else 'Higher is better ↑' if direction=='up' else 'Lower is better ↓',fontsize=9.4)
        ax.grid(axis='y',color='#DEE2E6',linewidth=.7);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        if percent:ax.yaxis.set_major_formatter(PercentFormatter(1.))
        axes_meta.append(dict(profile=profile,metric=metric,limits=list(limits),scale=ax.get_yscale(),all_intervals_visible=True))
    def save(fig,name):
        for ext in ('png','svg'):
            path=figures/(name+'.'+ext);fig.savefig(path,dpi=180,facecolor='white');files.append(path.name)
        plt.close(fig)
    def box_values(profile,metric,method):
        if metric=='DCS':
            matched=set(summary[profile]['common_D_positive_ids'])
            return [float(r['DCS_family']) for r in family_data if r['profile']==profile and r['method']==method and r['family'] in matched]
        original='D_recall' if metric=='D_recall_old' else metric
        return [float(r['value']) for r in original_boxes if r['figure']==profile and r['profile']==profile and r['metric']==original and r['method']==method]
    def box_panel(ax,profile,metric,title,direction,percent):
        values=[box_values(profile,metric,m) for m in METHODS]
        shared=[box_values(p,metric,m) for p in ('challenging','moderate') for m in METHODS]
        limits=whisker_limits(shared,percent=percent)
        if metric=='wall':limits=(0.,limits[1])
        for i,(m,v,c) in enumerate(zip(METHODS,values,COLORS),1):
            if not v:continue
            art=ax.boxplot([v],positions=[i],widths=.56,patch_artist=True,showfliers=False,whis=1.5,manage_ticks=False,
                boxprops=dict(facecolor=c,alpha=.72,edgecolor='#303845'),medianprops=dict(color='#17212C',linewidth=1.7),
                whiskerprops=dict(color='#586270'),capprops=dict(color='#586270'))
            assert not art['fliers']
            s=boxplot_stats(v,whis=1.5)[0]
            box_records.append(dict(profile=profile,metric=metric,method=m,n=len(v),q1=float(s['q1']),median=float(s['med']),q3=float(s['q3']),whislo=float(s['whislo']),whishi=float(s['whishi'])))
        ax.set_xlim(.4,6.6);ax.set_ylim(*limits);ax.set_xticks(range(1,7),[label+'\nn='+str(len(v)) for label,v in zip(LABELS,values)],fontsize=8.5)
        ax.set_title(title,loc='left',weight='bold',fontsize=11,pad=9)
        ax.set_ylabel('Greater species overlap ↑' if metric=='DCS' else 'Higher is better ↑' if direction=='up' else 'Lower is better ↓',fontsize=9.4)
        ax.grid(axis='y',color='#DEE2E6',linewidth=.7);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
        if percent:ax.yaxis.set_major_formatter(PercentFormatter(1.))
        axes_meta.append(dict(profile=profile,metric=metric,kind='boxplot',limits=list(limits),scale=ax.get_yscale(),individual_points=0,fliers_displayed=False))
    for profile in ('challenging','moderate'):
        sites=50 if profile=='challenging' else 100;n=summary[profile]['common_D_positive_families']
        fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.32,hspace=.63)
        specs=[('T2_F1','Transfer F1 · true T2 > 0','up',True),('D_recall_old','Duplication recall · true D > 0','up',True),('X_recall','X recall · true X > 0','up',True),
            ('DCS','Mean DCS · common inferred-D families','up',True),('wall','Whole-command wall time (s)','down',False),('RF','Normalized unrooted RF error','down',True)]
        for ax,(metric,title,direction,percent) in zip(axes.flat,specs):panel(ax,profile,metric,title,direction,percent)
        fig.suptitle(f'aioi 0.1.24-dev / GeneRax 2.1.3 · {profile} · {sites} sites',fontsize=17,weight='bold',y=.97)
        fig.text(.065,.91,'Absolute mean DCS replaces relative removal selectivity. Same 120-family cohort; one DTLX configuration.',fontsize=11,color='#364152')
        fig.text(.065,.025,'Points = family means; bars = 95% paired, stratified family-bootstrap CIs (10,000 draws). Individual observations hidden.\n'
            f'DCS: common {n} families with inferred D in all six methods; DCS averaged over D nodes within family. H for X models, G otherwise.\n'
            'DCS is species-overlap support, not inference accuracy. Other panels retain their original data and eligibility. Wall time is linear from zero.',fontsize=9.1,color='#364152',linespacing=1.5)
        save(fig,'rf-power-20261027-v1-point-mean-dcs-'+profile)
        fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.32,hspace=.63)
        for ax,(metric,title,direction,percent) in zip(axes.flat,specs):box_panel(ax,profile,metric,title,direction,percent)
        fig.suptitle(f'aioi 0.1.24-dev / GeneRax 2.1.3 · {profile} · {sites} sites',fontsize=17,weight='bold',y=.97)
        fig.text(.065,.91,'Mean DCS per family replaces relative removal selectivity. Same 120-family cohort; one DTLX configuration.',fontsize=11,color='#364152')
        fig.text(.065,.025,'Median / middle 50%; whiskers = 1.5×IQR. Individual points and outliers hidden; axes use visible whiskers.\n'
            f'DCS: common {n} D-positive families, H for X models and G otherwise. Undefined DCS is not replaced with zero.\n'
            'DCS summarizes species-overlap support; D counts, precision and recall are provided separately. Wall time is linear from zero.',fontsize=9.1,color='#364152',linespacing=1.5)
        save(fig,'rf-power-20261027-v1-box-mean-dcs-'+profile)
        fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.32,hspace=.63)
        specs=[('DCS','Reported D: mean DCS · matched families','up',True),('DCS_G','Final G: mean DCS · species overlap > 0','up',True),('D_count','Inferred D events / family','down',False),
            ('D_precision','D precision · pooled event counts','up',True),('D_recall','D recall · pooled event counts','up',True),('DCS_pooled','Reported D: node-pooled mean DCS','up',True)]
        for ax,(metric,title,direction,percent) in zip(axes.flat,specs):panel(ax,profile,metric,title,direction,percent)
        # Counts have a target rather than an unconditional better direction.
        truth_mean=sum(r['D_TP']+r['D_FN'] for r in rows_numeric(source,profile,METHODS[0]))/120
        axes[0,2].axhline(truth_mean,color='#475467',linestyle='--',linewidth=1.)
        axes[0,2].set_ylabel('Closer to truth is better',fontsize=9.4)
        axes[0,2].text(.98,.95,f'True D / family = {truth_mean:.3f}',transform=axes[0,2].transAxes,ha='right',va='top',fontsize=9,color='#475467')
        fig.suptitle(f'Duplication support and accuracy · {profile} · {sites} sites',fontsize=17,weight='bold',y=.97)
        fig.text(.065,.91,'Same 120 families. Mean DCS is descriptive support; read it alongside D counts, precision and recall.',fontsize=11,color='#364152')
        fig.text(.065,.025,'Bars = 95% family-bootstrap CIs; nodes are never treated as independent replicates. Undefined per-family DCS stays missing.\n'
            f'Reported D: {n} matched D-positive families. Final G: {summary[profile]["G_SO_positive_families"]} common multi-copy families, using the same species-overlap rule.\n'
            'Node-pooled DCS weights families by their inferred D count; family means weight the matched families equally. Counts / precision / recall use all 120 families.',fontsize=9.1,color='#364152',linespacing=1.5)
        save(fig,'rf-power-20261027-v1-mean-dcs-detail-'+profile)
    dump(output/'box-statistics.json',box_records)
    proof.update(figures={name:sha(figures/name) for name in files},axes=axes_meta,all_intervals_visible=True,
        old_non_DCS_values_and_CIs_unchanged=True,wall_time_linear_from_zero=True)
    dump(output/'validation.json',proof)


def rows_numeric(source,profile,method):
    # The observed truth count is TP+FN and does not depend on the method.
    return [dict(D_TP=int(r['TP']),D_FN=int(r['FN'])) for r in rows(source/'event-metrics.csv')
            if r['profile']==profile and r['method']==method and r['event']=='D']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,default=ROOT/'benchmarks/results/rf-power-20261027-v1')
    parser.add_argument('--directory',type=Path,default=ROOT/'docs/validation/rf-power-20261027-v1')
    args=parser.parse_args();source=args.directory.resolve();output=source/'mean-dcs';figures=ROOT/'docs/figures'
    stats,summary,proof=collect(args.base.resolve(),source,output);render(stats,summary,proof,source,output,figures)
    print(dict(status='passed',family_rows=1440,summary_groups=96,figures=6,common_D_positive={p:r['common_D_positive_families'] for p,r in summary.items()}))
