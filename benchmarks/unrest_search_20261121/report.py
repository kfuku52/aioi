"""Summarize paired family-level effects, audit rooting and export the figure."""
from collections import Counter, defaultdict
import json

import dendropy
from dendropy.calculate.treecompare import symmetric_difference
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from study import ARMS, HERE, OUT, ROOT, panel, records, sha, summary, parse


def independent(text, taxa):
    t=dendropy.Tree.get(data=text,schema='newick',taxon_namespace=taxa,rooting='force-rooted',preserve_underscores=True)
    split=min(tuple(sorted(x.taxon.label for x in n.leaf_iter())) for n in t.seed_node.child_nodes())
    t.is_rooted=False
    t.encode_bipartitions()
    return t,split


def f1(t):
    tp,fp,fn=t.T
    denominator=2*tp+fp+fn
    return np.divide(2*tp,denominator,out=np.full_like(denominator,np.nan,dtype=float),where=denominator>0)


def estimates(matrix, indices):
    sample=matrix[indices]
    return dict(rf=sample[:,:,0].mean(1),root=sample[:,:,1].mean(1),
                f1=f1(sample[:,:,2:5].sum(1)),wall=np.median(sample[:,:,5],axis=1))


def ci(x):
    ok=x[np.isfinite(x)]
    return np.quantile(ok,[.025,.975]).tolist() if len(ok) else [None,None]


def analysis(rows, by_regime=False):
    strata=defaultdict(list)
    for i,r in enumerate(rows):strata[r['generator'],r['regime'] if by_regime else r['condition']].append(i)
    rng=np.random.default_rng(417921)
    draw=np.column_stack([rng.choice(v,(4000,len(v)),replace=True) for _,v in sorted(strata.items())])
    result=dict(n=len(rows),nj_rf=np.mean([r['nj']['rf'] for r in rows]),nj_exact=sum(r['nj']['rf']==0 for r in rows),
                positive_families=sum(bool(r['truth_T2']) for r in rows),truth_events=sum(len(r['truth_T2']) for r in rows),arms={},comparisons={})
    data={};boot={}
    for arm in ARMS:
        vals=[r['arms'][arm] for r in rows]
        def costs(v,metric):
            return (max if metric=='rss' else sum)(part[metric] for part in v['costs'].values())
        matrix=np.array([[v['rf'],v['root'],*v['T2'],costs(v,'wall'),costs(v,'cpu'),costs(v,'rss')/2**20] for v in vals])
        data[arm]=matrix
        boot[arm]=estimates(matrix,draw)
        est=estimates(matrix,np.arange(len(rows))[None,:])
        result['arms'][arm]=dict(**{k:float(v[0]) if np.isfinite(v[0]) else None for k,v in est.items()},
            ci={k:ci(v) for k,v in boot[arm].items()},root_n=int(matrix[:,1].sum()),exact_topology=int((matrix[:,0]==0).sum()),
            t2=matrix[:,2:5].sum(0).astype(int).tolist(),cpu_median=np.median(matrix[:,6]),rss_median=np.median(matrix[:,7]),
            search_wall_median=np.median([v['costs']['search']['wall'] for v in vals]),
            peak_rescore_error=max(abs(v['rescore_gap']) for v in vals),peak_direct_error=max((abs(v['direct_shift']) for v in vals if 'direct_shift'in v),default=None))
        if arm!='ordinary':
            result['arms'][arm].update(changed_from_nj=sum(v['moves']>0 for v in vals),moves=sum(v['moves'] for v in vals),
                proposals=sum(v['proposals'] for v in vals),profiles=sum(v['profiles'] for v in vals),forward_evaluations=sum(v['forwards'] for v in vals))
    for other in ['late','ordinary','cycle']:
        arm='unrest'
        diff={}
        for k in ('rf','root','f1'):
            v,w=result['arms'][arm][k],result['arms'][other][k]
            diff[k]=dict(estimate=v-w if v is not None and w is not None else None,ci=ci(boot[arm][k]-boot[other][k]))
        ratios=data[arm][:,5]/data[other][:,5]
        diff['wall_ratio']=dict(estimate=np.median(ratios),ci=ci(np.median(ratios[draw],axis=1)))
        d=data[arm][:,:2]-data[other][:,:2]
        diff['rf_better_tie_worse']=[int((d[:,0]<0).sum()),int((d[:,0]==0).sum()),int((d[:,0]>0).sum())]
        diff['root_gain_loss']=[int((d[:,1]>0).sum()),int((d[:,1]<0).sum())]
        pairs=[(summary(parse(r['arms'][arm]['tree'])),summary(parse(r['arms'][other]['tree']))) for r in rows]
        diff['same_unrooted_tree']=sum(a[2]==b[2] for a,b in pairs)
        diff['same_rooted_tree']=sum(a[1]==b[1] for a,b in pairs)
        categories=defaultdict(list)
        for row,(a,b) in zip(rows,pairs):
            category='same_rooted' if a[1]==b[1] else 'root_only' if a[2]==b[2] else 'different_topology'
            categories[category].append(row)
        diff['by_tree_change']={cat:dict(n=len(group),T2={m:np.array([r['arms'][m]['T2'] for r in group]).sum(0).tolist()
            for m in (arm,other)}) for cat,group in categories.items()}
        if other!='cycle':
            joint=np.array([(r['arms'][arm]['sequence']+r['arms'][arm]['reconciliation'])-
                           (r['arms'][other]['sequence']+r['arms'][other]['reconciliation']) for r in rows])
            diff['joint_nats']=dict(median=np.median(joint),mean=np.mean(joint),
                higher_tie_lower=[int((joint>1e-6).sum()),int((abs(joint)<=1e-6).sum()),int((joint< -1e-6).sum())])
        result['comparisons'][other]=diff
    return result


def figure(stats, rows, name='comparison', cohort='Mixed substitution processes'):
    labels=['Ordinary search\n→ UNREST root','GTR NNI\n→ UNREST root','UNREST NNI\nfrom NJ','3-cycle NNI\nfrom NJ']
    colors=['#64768a','#418b87','#c45f32','#7b68a3']
    fig,axs=plt.subplots(2,2,figsize=(10,6.7),layout='constrained')
    for ax,k,title in zip(axs.flat,('rf','root','f1','wall'),('Mean normalized RF  ↓ better','Correct root split (%)  ↑ better',
                                                         'Directed transfer micro-F1  ↑ better','Wall time per family (s)  ↓ better')):
        for i,a in enumerate(ARMS):
            est=stats['arms'][a]
            if k=='wall':
                times=[sum(p['wall'] for p in r['arms'][a]['costs'].values()) for r in rows]
                box=ax.boxplot(times,positions=[i],widths=.48,whis=1.5,showfliers=False,patch_artist=True,
                               manage_ticks=False,medianprops={'color':'#182335','linewidth':1.5})
                box['boxes'][0].set_facecolor(colors[i]);box['boxes'][0].set_alpha(.70)
            else:
                factor=100 if k=='root' else 1
                val,lo,hi=np.array([est[k],*est['ci'][k]])*factor
                ax.vlines(i,lo,hi,color=colors[i],lw=2)
                ax.plot(i,val,'o',color=colors[i],ms=7)
        ax.set(xticks=range(4),xticklabels=labels,xlim=(-.55,3.55),title=title)
        ax.spines[['right','top']].set_visible(False);ax.grid(axis='y',alpha=.18)
        if k in ('rf','wall'):ax.set_ylim(bottom=0)
        ax.tick_params(axis='x',labelsize=9)
    fig.suptitle(f'{cohort}  ·  {len(rows)} paired DNA families',fontsize=15)
    for ext in ['png','pdf']:fig.savefig(OUT/(name+'.'+ext),dpi=180)
    plt.close(fig)


def main():
    manifest=json.loads((OUT/'run.json').read_text())
    path=OUT/'families.jsonl.gz'
    assert sha(path)==manifest['results'] and sha(HERE/'design.md')==manifest['design']
    cases={c['family']:c for c in panel()}
    raw=records(path)
    assert len(cases)==len(raw)==len({r['family'] for r in raw})==120
    ext=json.loads((OUT/'general-run.json').read_text())
    assert ext['base']==sha(OUT/'run.json') and ext['results']==sha(OUT/'general-extra.jsonl.gz')
    extra=records(OUT/'general-extra.jsonl.gz')
    assert len(extra)==100 and not set(cases)&{r['family'] for r in extra}
    general_cases=records(ROOT/'docs/validation/unrest-root-20261120/general.jsonl.gz')
    assert {c['family'] for c in general_cases}=={r['family'] for r in raw+extra if r['condition']=='general_UNREST'}
    cases.update({c['family']:c for c in general_cases if c['family'] not in cases})
    assert len(cases)==220
    inv={a:Counter() for a in ARMS}
    for row in raw+extra:
        c=cases[row['family']]
        if 'truth_T2' in c:assert row['truth_T2']==c['truth_T2']
        taxa=dendropy.TaxonNamespace()
        true,split=independent(c['truth_root'],taxa)
        for a in ARMS:
            v=row['arms'].get(a,{'status':'missing'})
            inv[a][v['status']]+=1
            if v['status'] not in ('success','partial'):continue
            gene,root=independent(v['tree'],taxa)
            assert int(root==split)==v['root']
            assert abs(symmetric_difference(gene,true)/(2*(row['n']-3))-v['rf'])<1e-12
            calls=Counter(v['calls']);truth=Counter(row['truth_T2'])
            assert [sum((truth&calls).values()),sum((calls-truth).values()),sum((truth-calls).values())]==v['T2']
    paired=[r for r in raw if all(r['arms'][a]['status'] in ('partial','success') for a in ARMS)]
    complete=[r for r in paired if all(r['arms'][a]['status']=='success' for a in ARMS)]
    results=dict(inventory_220=inv,inventory={a:Counter(r['arms'][a]['status'] for r in raw) for a in ARMS},all=analysis(paired),complete_only=analysis(complete) if len(complete)!=len(paired) and complete else None)
    results['by_condition']={c:analysis([r for r in paired if r['condition']==c]) for c in sorted({r['condition'] for r in paired})}
    general=[r for r in raw+extra if r['condition']=='general_UNREST']
    matched=[r for r in general if all(r['arms'][a]['status'] in ('partial','success') for a in ARMS)]
    results['general_inventory']={a:Counter(r['arms'][a]['status'] for r in general) for a in ARMS}
    results['general']=analysis(matched,True)
    good=[r for r in matched if all(r['arms'][a]['status']=='success' for a in ARMS)]
    if good and len(good)!=len(matched):results['general_complete_only']=analysis(good,True)
    setup_path=OUT/'gtr-setup.jsonl.gz'
    assert sha(setup_path)==json.loads((OUT/'gtr-setup.json').read_text())['results']
    setup={r['family']:r['cost'] for r in records(setup_path)}
    assert setup.keys()==cases.keys()
    for group,items in [('all',paired),('general',matched)]:
        with_setup={}
        for a in ARMS:
            times={}
            for r in items:
                steps=list(r['arms'][a]['costs'].values())
                if a in ('late','cycle'):steps.append(setup[r['family']])
                times[r['family']]={metric:(max if metric=='rss' else sum)(p[metric] for p in steps) for metric in ('wall','cpu','rss')}
            with_setup[a]=dict(wall=np.median([v['wall'] for v in times.values()]),cpu=np.median([v['cpu'] for v in times.values()]),
                               rss_mib=np.median([v['rss']/2**20 for v in times.values()]))
        results[group]['with_gtr_setup']=with_setup
        results[group]['setup_median_s']=np.median([setup[r['family']]['wall'] for r in items])
        results[group]['paired_ratio_with_gtr_setup']=np.median([sum(p['wall'] for p in r['arms']['unrest']['costs'].values())/
            (sum(p['wall'] for p in r['arms']['late']['costs'].values())+setup[r['family']]['wall']) for r in items])
    results['report']=sha(HERE/'report.py')
    figure(results['general'],matched,'general','General UNREST generating process')
    (OUT/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    figure(results['all'],paired)


if __name__=='__main__':main()
