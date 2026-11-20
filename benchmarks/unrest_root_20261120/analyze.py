"""Summarize paired root calls and process costs from immutable per-edge scores."""
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from panel import HERE,OUT,OLD,records,sha
from trees import parse,summary

METHODS=('rec','jc','cycle','unrest','jc_joint','cycle_joint','unrest_joint')
COLORS=['#186e64','#ad582e']


def credit(edges,method):
    arm=method.removesuffix('_joint')
    def ll(e):
        v=e[arm]
        if method.endswith('_joint'):
            if e['rec'] is None:return -np.inf
            v+=e['rec']
        return -np.inf if v is None else v
    scores=np.array([ll(e) for e in edges]);best=scores.max()
    assert np.isfinite(best)
    win=np.flatnonzero(scores>=best-1e-6)
    return sum(edges[i]['truth'] for i in win)/len(win)


def bootstrap(rows,key1,key2):
    cells=defaultdict(list)
    for r in rows:cells[r['generator'],r['regime'],r['condition']].append(r[key2]-r[key1])
    rng=np.random.default_rng(392041)
    draws=np.zeros(4000)
    for k in sorted(cells):
        v=cells[k]
        draws+=rng.choice(v,(4000,len(v)),replace=True).sum(axis=1)
    return list(np.percentile(draws/len(rows),[2.5,97.5]))


def group(rows):
    out=dict(n=len(rows),available=sum(r['available'] for r in rows),
             correct={k:sum(r[k] for r in rows) for k in METHODS})
    for k in ('sequence','joint'):
        c,u=('cycle','unrest') if k=='sequence' else ('cycle_joint','unrest_joint')
        d=np.array([r[u]-r[c] for r in rows])
        out[k]=dict(difference=d.mean(),ci=bootstrap(rows,c,u),gain=int((d>0).sum()),loss=int((d<0).sum()))
    return out


def plot(summary,rows):
    fig,axs=plt.subplots(1,3,figsize=(11.2,3.8),width_ratios=(1.06,1.06,1),layout='constrained')
    for ax,cohort,title in zip(axs[:2],('previous','new'),('Previous panel (540)','General UNREST (120)')):
        data=summary[cohort]
        for i,(m,color,name) in enumerate(zip(('cycle','unrest'),COLORS,('aioi 3-cycle','IQ-TREE UNREST'))):
            vals=[data['correct'][m+s]/data['n']*100 for s in ('','_joint')]
            bars=ax.bar(np.arange(2)+(i-.5)*.35,vals,.34,color=color,label=name)
            ax.bar_label(bars,fmt='%.1f',fontsize=9,padding=3)
        ax.set(ylim=(0,103),xticks=[0,1],xticklabels=['Sequence','Sequence\n+ DTLX'],ylabel='Correct root (%) · higher is better',title=title)
    ax=axs[-1]
    xx=[[r['cost'][k]['wall'] for r in rows] for k in ('cycle','unrest_joint')]
    boxes=ax.boxplot(xx,tick_labels=['aioi 3-cycle','IQ-TREE\nUNREST'],patch_artist=True,showfliers=False,whis=1.5,
                     medianprops={'color':'#222','linewidth':1.5})
    for patch,color in zip(boxes['boxes'],COLORS):patch.set(facecolor=color,alpha=.7)
    high=max(max(l.get_ydata()) for l in boxes['whiskers'])
    ax.set(ylim=(0,high*1.06),ylabel='Wall (s/family) · lower is better',title='All midpoint roots + DTLX')
    for ax in axs:
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='y',color='#dfe6e3',lw=.6);ax.set_axisbelow(True)
    fig.legend(*axs[0].get_legend_handles_labels(),loc='outside lower center',frameon=False,ncol=2)
    for ext in ('png','pdf'):fig.savefig(OUT/('root-comparison.'+ext),dpi=180)
    plt.close(fig)


def main():
    inputs={r['family']:r for r in records(OLD)+records(OUT/'general.jsonl.gz')}
    dataset=OUT/'root-profiles.jsonl.gz'
    assert sha(dataset)==json.loads((OUT/'root-run.json').read_text())['results']
    rows=records(dataset)
    assert {r['family'] for r in rows}==inputs.keys() and len(rows)==len(inputs)==660
    completed=[r for r in rows if r['status']=='success']
    for r in completed:
        c=inputs[r['family']]
        truth=summary(parse(c['truth_root']))[3]
        edges=r.pop('edges')
        assert r['m']==len(edges)==len({tuple(e['split']) for e in edges})==2*len(c['mapping'])-3
        assert all(e['truth']==(tuple(e['split'])==truth) for e in edges)
        assert r['available']==any(e['truth'] for e in edges)
        r.update({method:credit(edges,method) for method in METHODS})
    stable=lambda r:r['condition']!='general_UNREST'
    result=dict(families=len(rows),inventory=dict(Counter(r['status'] for r in rows)),
                edges=sum(r['m'] for r in completed),previous=group([r for r in completed if stable(r)]),
                new=group([r for r in completed if not stable(r)]),
                conditions={k:group([r for r in completed if r['condition']==k]) for k in sorted({r['condition'] for r in completed})})
    result['median']={arm:{k:float(np.median([r['cost'][arm][k] for r in completed])) for k in ('wall','cpu','rss')}
                      for arm in ('cycle','unrest_sequence','unrest_joint')}
    result['joint_paired_wall_ratio']=float(np.median([r['cost']['unrest_joint']['wall']/r['cost']['cycle']['wall'] for r in completed]))
    result['num_unrest_oracles']=sum('oracle_abs_error' in r for r in completed)
    result['max_unrest_oracle_error']=max(r.get('oracle_abs_error',0) for r in completed)
    result['max_gtr_log_error']=max(abs(r['gtr_difference']) for r in completed)
    result['source_rows_sha256']=sha(dataset)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    with gzip.open(OUT/'family-summary.jsonl.gz','wt') as stream:
        for r in rows:stream.write(json.dumps(r,separators=(',',':'))+'\n')
    plot(result,completed)

if __name__=='__main__':
    main()
