"""Paired stratified readout and publication figure; all families retained."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import cbook
from generate_panel import OUT, CONDS
from confirm import parse, summary
from normalize_calls import family_rows

ARMS = ('A', 'B', 'R', 'C')
NAMES = {'A':'Ordinary', 'B':'Root only', 'R':'Reversible NNI', 'C':'Nonreversible NNI'}
LABELS = {'reversible':'Reversible JC', 'circulation':'Matched circulation',
          'off_axis':'Off-axis circulation','gc_shift':'GC shift'}
COLORS = {'A':'#686F78','B':'#11978E','R':'#B97B24','C':'#5C53B1'}


def interval(x):
    return [float(v) for v in np.quantile(x,[.025,.975])]


def event_f1(t):
    return 2*t[...,0]/(2*t[...,0]+t[...,1]+t[...,2])


def subset(rows, rng):
    strata = defaultdict(list)
    for i,r in enumerate(rows):
        strata[r['condition'],r['generator'],r['regime']].append(i)
    ix = np.concatenate([rng.choice(indices,(4000,len(indices))) for indices in strata.values()],axis=1)
    result = {'n':len(rows), 'arms':{}, 'paired':{}}
    reps = {}
    for arm in ARMS:
        rf = np.array([r[arm]['rf'] for r in rows])
        root = np.array([r[arm]['root'] for r in rows])
        events = np.array([r[arm]['T2'] for r in rows])
        cost = lambda r,k: r['ordinary_cost'][k]+r[arm].get('search_cost',{}).get(k,0)
        wall = [cost(r,'wall') for r in rows]
        cpu = [cost(r,'cpu') for r in rows]
        rss = [max(r['ordinary_cost']['rss'],r[arm].get('search_cost',{}).get('rss',0))/2**20 for r in rows]
        reps[arm] = dict(rf=rf[ix].mean(axis=1),root=root[ix].mean(axis=1),F1=event_f1(events[ix].sum(axis=1)))
        item = dict(rf=float(rf.mean()),root=float(root.mean()),root_correct=int(root.sum()),
            F1=float(event_f1(events.sum(axis=0))),T2=events.sum(axis=0).tolist(),wall=float(np.median(wall)),
            cpu=float(np.median(cpu)),rss_mib=float(np.median(rss)),
            extra_wall=float(np.median([r[arm].get('search_cost',{}).get('wall',0) for r in rows])),
            fixed_decode_wall=float(np.median([r[arm]['rescore_cost']['wall'] for r in rows])),
            ci={k:interval(x) for k,x in reps[arm].items()})
        if arm in 'CR':
            item.update(moves_hist=dict(Counter(r[arm]['moves'] for r in rows)),
               evaluations=sum(r[arm]['evaluations'] for r in rows),neighbors=sum(r[arm]['neighbors'] for r in rows))
        result['arms'][arm] = item
    for after,before in [('B','A'),('C','B'),('C','R'),('R','A')]:
        key = after+'-'+before
        d = np.array([r[after]['rf']-r[before]['rf'] for r in rows])
        result['paired'][key] = {k:{
            'delta':result['arms'][after][k]-result['arms'][before][k],
            'ci':interval(reps[after][k]-reps[before][k])} for k in ['rf','root','F1']}
        result['paired'][key].update(rf_lower=int((d<0).sum()),rf_higher=int((d>0).sum()),rf_tied=int((d==0).sum()),
            root_split_changed=sum(summary(parse(r[after]['tree']))[3] != summary(parse(r[before]['tree']))[3] for r in rows),
            topology_changed=sum(summary(parse(r[after]['tree']))[2] != summary(parse(r[before]['tree']))[2] for r in rows))
    mixed = np.sum([r['original_mixed_T2'] for r in rows],axis=0)
    result['ordinary_mixed'] = {'T2':mixed.tolist(),'F1':float(event_f1(mixed))}
    return result


def plot(summary_data, rows):
    conds = ['reversible','circulation','off_axis','gc_shift']
    fig, axes = plt.subplots(2,2,figsize=(11,7.5), layout='constrained')
    x = np.arange(4)
    labels = ['Reversible\nJC','Matched\ncirculation','Off-axis\ncirculation','GC\nshift']
    for ax,k,title in zip(axes.flat,['rf','root','F1','wall'],[
            'Unrooted tree error','Correct root split','Directed transfer recovery','Time per family']):
        for j,arm in enumerate(ARMS):
            color = COLORS[arm]
            pos = x+(j-1.5)*.19
            if k=='wall':
                groups = [[r['ordinary_cost']['wall']+r[arm].get('search_cost',{}).get('wall',0)
                           for r in rows if r['condition']==c] for c in conds]
                ax.boxplot(groups,positions=pos,widths=.15,showfliers=False,whis=1.5,manage_ticks=False,
                           patch_artist=True,boxprops=dict(facecolor=color,alpha=.78,edgecolor=color),
                           medianprops=dict(color='black',lw=1),whiskerprops=dict(color=color),capprops=dict(color=color))
            else:
                for xx,c in zip(pos,conds):
                    a=summary_data[c]['arms'][arm]
                    ax.bar(xx,a[k],width=.16,color=color)
                    ax.vlines(xx,*a['ci'][k],color='#29282D',lw=1)
                    for bound in a['ci'][k]:
                        ax.hlines(bound,xx-.025,xx+.025,color='#29282D',lw=1)
        ax.set_title(title,loc='left',fontweight='bold',fontsize=12)
        ax.set_ylabel({'rf':'Mean normalized RF ↓ better', 'root':'Fraction correct ↑ better',
                       'F1':'Micro-F1 ↑ better','wall':'Wall time, seconds ↓ better'}[k])
        ax.set_xticks(x,labels)
        ax.tick_params(length=0)
        ax.set_axisbelow(True); ax.grid(axis='y',color='#DDE1E5',linewidth=.6)
        ax.spines[['top','right','left']].set_visible(False)
        if k=='wall':
            top=max(cbook.boxplot_stats([r['ordinary_cost']['wall']+r[a].get('search_cost',{}).get('wall',0)
                for r in rows if r['condition']==c],whis=1.5)[0]['whishi'] for a in ARMS for c in conds)
            ax.set_ylim(0,top*1.06)
        else:
            ax.set_ylim(bottom=0)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=COLORS[a],label=NAMES[a]) for a in ARMS],
               loc='outside upper center',ncols=4,frameon=False)
    for ext in ['png','pdf']:
        fig.savefig(OUT/('comparison.'+ext),dpi=180,facecolor='white')
    plt.close(fig)


def main():
    rows=family_rows()
    assert len(rows)==len({r['family'] for r in rows})==432
    complete=[r for r in rows if r['status']=='success']
    rng=np.random.default_rng(16837)
    report={'status':dict(Counter(r['status'] for r in rows))}
    with gzip.open(OUT/'inputs.jsonl.gz','rt') as f:
        expected={c['family'] for c in map(json.loads,f)}
    assert {r['family'] for r in rows}==expected
    for cond in (*CONDS,'all'):
        rr=[r for r in complete if cond=='all' or r['condition']==cond]
        if rr: report[cond]=subset(rr,rng)
    report['gates']={
        'all_rows_complete':len(complete)==432,
        'matched_RF_C_vs_B':report['circulation']['paired']['C-B']['rf']['ci'][1]<0,
        'matched_RF_C_vs_R':report['circulation']['paired']['C-R']['rf']['ci'][1]<0,
        'pooled_T2_noninferiority':report['all']['paired']['C-B']['F1']['ci'][0]>=-.02,
        'control_RF_noninferiority':all(report[c]['paired']['C-B']['rf']['ci'][1]<=.02 for c in CONDS if c!='circulation')}
    (OUT/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    plot(report,complete)


if __name__=='__main__':
    main()
