"""Summarize paired family costs, verify numeric equivalence and draw linear boxplots."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np
from bench import records, sha


def main(directory):
    receipt=json.loads((directory/'confirm-receipt.json').read_text())
    path=directory/'confirm.jsonl.gz'
    assert sha(path)==receipt['results']
    rows=records(path)
    assert len(rows)==len({(r['family'],r['model'],r['build'],r['rep']) for r in rows})==660*4*3
    assert all(r['status']=='success' for r in rows)
    by_family=defaultdict(dict)
    for r in rows:by_family[r['family']][r['build'],r['model'],r['rep']]=r
    groups=defaultdict(list)
    summary={'inventory':dict(Counter(r['status'] for r in rows)), 'families':len(by_family),
             'repetitions':3, 'arms':{}, 'equivalence':{}, 'paired_wall_ratios':{}}
    costs={}
    models=['circulation','unrest']
    for i,f in enumerate(sorted(by_family)):
        group=by_family[f]
        groups[next(iter(group.values()))['condition']].append(i)
        assert len(group)==12
        for m in models:
            old=group['before',m,0]
            new=group['after',m,0]
            check=summary['equivalence'].setdefault(m,dict(edges=0,same_rank=0,max_ll_delta=0.,max_weight_delta=0.,
                    exact_score_vector_families=0,exact_primary_families=0))
            check['edges']+=old['n']
            check['max_ll_delta']=max(check['max_ll_delta'],new['max_score_delta'])
            check['max_weight_delta']=max(check['max_weight_delta'],new['max_weight_delta'])
            check['same_rank']+=new['same_sequence_and_joint_winners']
            check['exact_score_vector_families']+=old['score_hash']==new['score_hash']
            check['exact_primary_families']+=old['primary']==new['primary']
            assert old['primary']==new['primary']
            assert new['same_sequence_and_joint_winners'] and new['max_score_delta']<1e-7
            if m=='unrest':
                assert old['fit_hash']==new['fit_hash']
                for b in ['before','after']:
                    k=b+'_reported_evaluations'
                    check[k]=check.get(k,0)+group[b,m,0]['forward_evaluations']
            for b in ['before','after']:
                reps=[group[b,m,j] for j in range(3)]
                assert len({r['root_report'] for r in reps})==len({r['primary'] for r in reps})==1
                for k in ['wall','cpu','rss']:
                    costs.setdefault((b,m,k),[]).append(float(np.median([r['cost'][k] for r in reps])))
    for (b,m,k),values in costs.items():
        summary['arms'].setdefault(b+'_'+m,{})[k]=dict(zip(['q1','median','q3'],np.percentile(values,[25,50,75])))
    # Resample families within generation condition. Each sampled unit retains
    # both model times, both binary versions and all three repetitions.
    rng=np.random.default_rng(168972)
    indices=np.concatenate([rng.choice(g,(4000,len(g)),replace=True) for g in groups.values()],axis=1)
    for label,left,right in [('after_over_before_'+m,('after',m),('before',m)) for m in models]+[
            ('unrest_over_three_cycle_after',('after','unrest'),('after','circulation'))]:
        ratios=np.array(costs[left+('wall',)])/costs[right+('wall',)]
        summary['paired_wall_ratios'][label]=dict(median=float(np.median(ratios)),
            ci95=np.percentile(np.median(ratios[indices],axis=1),[2.5,97.5]).tolist(),faster_families=int(sum(ratios<1)))
    (directory/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    normal_path=directory/'normal-search-summary.json'
    normal=json.loads(normal_path.read_text()) if normal_path.exists() else None
    panels=3 if normal else 2
    fig,axes=plt.subplots(1,panels,figsize=(4.25*panels,4.1))
    def boxes(ax,series,labels,colors):
        box=ax.boxplot(series,whis=1.5,showfliers=False,patch_artist=True,widths=.52)
        for body,color in zip(box['boxes'],colors):body.set_facecolor(color)
        for line in box['medians']:line.set_color('#172024')
        ax.set_xticks(range(1,len(labels)+1),labels)
        lo=min(min(w.get_ydata()) for w in box['whiskers'])
        hi=max(max(w.get_ydata()) for w in box['whiskers'])
        return lo,hi
    cs=['#aac7bc','#237a62','#b1c9d9','#286397']
    arms=[(b,m) for m in models for b in ['before','after']]
    _,high=boxes(axes[0],[1000*np.array(costs[a+('wall',)]) for a in arms],
               ['3-cycle\nbefore','3-cycle\nafter','UNREST\nbefore','UNREST\nafter'],cs)
    axes[0].set(ylim=(0,high*1.05),ylabel='Wall time per family (ms) ↓ better',title='All midpoint roots, 660 families')
    ratio=[np.array(costs['after',m,'wall'])/costs['before',m,'wall'] for m in models]
    low,high=boxes(axes[1],ratio,['3-cycle','UNREST'],[cs[1],cs[3]])
    axes[1].axhline(1,color='#555',linewidth=.9,linestyle='--')
    axes[1].set(ylim=(max(0,low-.025),max(1,high)+.035),ylabel='After / before wall time ↓ better',title='Paired change per family')
    if normal:
        search_path=directory/'normal-search.jsonl.gz'
        assert normal['results']==sha(search_path) and normal['binary']==receipt['binaries']['after']
        complete=defaultdict(list)
        for row in records(search_path):complete[row['family']].append(row)
        complete=[g for g in complete.values() if len(g)==4 and all(r['status']=='success' for r in g)]
        assert len(complete)==normal['matched_families']
        series=[[np.median([r['cost']['wall'] for r in g if r['model']==m]) for g in complete] for m in models]
        _,hi=boxes(axes[2],series,['3-cycle','UNREST'],[cs[1],cs[3]])
        axes[2].set(ylim=(0,hi*1.05),ylabel='Wall time per family (s) ↓ better',
                    title=f'Normal ML search, {len(complete)} paired')
    for ax in axes:ax.spines[['right','top']].set_visible(False)
    fig.tight_layout()
    for ext in ['png','pdf']:fig.savefig(directory/('native-timing.'+ext),dpi=180)
    plt.close(fig)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    main(parser.parse_args().directory)
