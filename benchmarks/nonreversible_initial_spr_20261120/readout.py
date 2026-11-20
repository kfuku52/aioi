"""Paired, history-stratified accuracy estimates and resource distributions."""
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import cbook,colors
from paired import ARMS, OUT, PREV, summary, parse, sha

OK={'success','partial'}
CONDS=('reversible','circulation','off_axis','gc_shift')
NAMES=['Ordinary SPR','Ordinary + joint root','Ordinary + reversible NNI','Ordinary + nonrev. NNI',
       'From NJ · reversible SPR','From NJ · nonrev. SPR']
LABELS=['Reversible\nJC','Matched\ncirculation','Off-axis\ncirculation','GC\nshift']


def f1(t):
    return 2*t[...,0]/(2*t[...,0]+t[...,1]+t[...,2])


def ci(a):return [float(x) for x in np.quantile(a,[.025,.975])]


def results(rows, rng, controls):
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r['condition'],r['generator'],r['regime']].append(i)
    ix=np.concatenate([rng.choice(v,(4000,len(v))) for v in groups.values()],axis=1)
    data={}
    boots={}
    split_cache={a:[summary(parse(r[a]['tree'])) for r in rows] for a in ARMS}
    for a in ARMS:
        rf=np.array([r[a]['rf'] for r in rows])
        root=np.array([r[a]['root'] for r in rows])
        t=np.array([r[a]['T2'] for r in rows])
        assert all(r[a]['T2'][0]+r[a]['T2'][2]==r['true_T2'] for r in rows)
        wall=np.array([r[a]['cost']['wall'] for r in rows])
        cpu=np.array([r[a]['cost']['cpu'] for r in rows])
        rss=np.array([r[a]['cost']['rss']/2**20 for r in rows])
        boots[a]=dict(rf=rf[ix].mean(1),root=root[ix].mean(1),F1=f1(t[ix].sum(1)))
        data[a]=dict(rf=float(rf.mean()),root=float(root.mean()),root_n=int(root.sum()),F1=float(f1(t.sum(0))),
                     T2=t.sum(0).tolist(),perfect=int((rf==0).sum()),wall=float(np.median(wall)),cpu=float(np.median(cpu)),
                     peak_mib=float(np.median(rss)),ci={k:ci(x) for k,x in boots[a].items()})
        if a in 'VN':
            data[a].update(capped=sum(r[a]['capped'] for r in rows),moves=dict(Counter(r[a]['moves'] for r in rows)),
                median_seq=float(np.median([r[a]['seq_trials'] for r in rows])),
                median_rate_evals=float(np.median([r[a]['rate_trials'] for r in rows])),
                median_proposals=float(np.median([r[a]['proposals'] for r in rows])))
    d={}
    for a,b in [('N','V'),('N','C'),('N','B'),('N','A'),('V','A')]:
        comp={k:dict(delta=data[a][k]-data[b][k],ci=ci(boots[a][k]-boots[b][k])) for k in ('rf','root','F1')}
        comp['rf_better_equal_worse']=[sum(np.sign(r[a]['rf']-r[b]['rf'])==v for r in rows).item() for v in (-1,0,1)]
        comp['changed_topology']=sum(x[2]!=y[2] for x,y in zip(split_cache[a],split_cache[b]))
        comp['changed_root']=sum(x[3]!=y[3] for x,y in zip(split_cache[a],split_cache[b]))
        ratio=np.array([r[a]['cost']['wall']/r[b]['cost']['wall'] for r in rows])
        comp['median_paired_wall_ratio']=float(np.median(ratio));comp['wall_ratio_ci']=ci(np.median(ratio[ix],1))
        d[a+'-'+b]=comp
    control=np.array([controls[r['family']]['root'] for r in rows])
    n=np.array([r['N']['root'] for r in rows])
    v=np.array([r['V']['root'] for r in rows])
    return dict(n=len(rows),truth_T2=sum(r['true_T2'] for r in rows),arms=data,paired=d,
        nj_mean_rf=float(np.mean([r['nj']['rf'] for r in rows])),nj_imperfect=sum(r['nj']['rf']>0 for r in rows),
        matched_root_only=dict(expected_correct=float(control.sum()),root=float(control.mean()),
            tie_families=sum(controls[r['family']]['ties']>1 for r in rows),
            N_minus_control=ci((n-control)[ix].mean(1)),control_minus_V=ci((control-v)[ix].mean(1))))


def figure(report,rows):
    fig,axes=plt.subplots(2,2,figsize=(13.6,8.3),layout='constrained')
    for ax,metric,label,fmt in zip(axes.flat[:3],['rf','root','F1'],
            ['Normalized unrooted RF ↓ better','Correct primary root (%) ↑ better','Directed transfer F1 ↑ better'],
            ['.4f','.1f','.3f']):
        mat=np.array([[report[c]['arms'][a][metric] for c in CONDS] for a in ARMS])
        if metric=='root':mat=100*mat
        cmap=colors.LinearSegmentedColormap.from_list('muted',['#f4f6f4','#c7deda','#83bcb3'])
        ax.imshow(mat,cmap=cmap.reversed() if metric=='rf' else cmap,aspect='auto')
        for i in range(len(ARMS)):
            for j in range(len(CONDS)):ax.text(j,i,format(mat[i,j],fmt),va='center',ha='center',fontsize=10)
        ax.set_yticks(range(len(ARMS)),NAMES);ax.set_xticks(range(len(CONDS)),LABELS)
        ax.set_title(label,loc='left',fontweight='bold')
        ax.axhline(3.5,color='white',lw=3)
        ax.tick_params(length=0)
        for spine in ax.spines.values():spine.set_visible(False)
    ax=axes[1,1]
    groups=[[r[a]['cost']['wall'] for r in rows] for a in ARMS]
    bp=ax.boxplot(groups,orientation='horizontal',whis=1.5,showfliers=False,patch_artist=True,manage_ticks=False,
                  medianprops=dict(color='#141b23',lw=1.6))
    for i,patch in enumerate(bp['boxes']):patch.set_facecolor('#87bab1' if i>=4 else '#b3c3d1')
    high=max(s['whishi'] for s in cbook.boxplot_stats(groups,whis=1.5))
    ax.set_xlim(0,1.04*high);ax.set_ylim(6.5,.5);ax.set_yticks(range(1,7),NAMES)
    ax.set_title('Wall time per family ↓ better',loc='left',fontweight='bold')
    ax.set_xlabel('Seconds (all four conditions)');ax.set_axisbelow(True);ax.grid(axis='x',alpha=.2)
    ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
    fig.savefig(OUT/'comparison.png',dpi=180,facecolor='white')
    fig.savefig(OUT/'comparison.pdf',facecolor='white')
    plt.close(fig)


if __name__=='__main__':
    with gzip.open(OUT/'families.jsonl.gz','rt') as f:rows=list(map(json.loads,f))
    with gzip.open(OUT/'root-control.jsonl.gz','rt') as f:controls={r['family']:r for r in map(json.loads,f)}
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f:ids={c['family'] for c in map(json.loads,f)}
    assert len(rows)==len(ids)==432 and {r['family'] for r in rows}==ids==controls.keys()
    manifest=json.loads((OUT/'run.json').read_text())
    assert sha(OUT/'families.jsonl.gz')==manifest['sha256']['families.jsonl.gz']
    rng=np.random.default_rng(16838)
    report={}
    for c in (*CONDS,'all'):
        allrows=[r for r in rows if c=='all' or r['condition']==c]
        complete=[r for r in allrows if all(r[a]['status'] in OK for a in ARMS)]
        report[c]=results(complete,rng,controls)
        report[c].update(expected=len(allrows),statuses={a:dict(Counter(r[a]['status'] for r in allrows)) for a in ARMS})
    report['gates']=dict(complete=report['all']['n']==432,
        matched_RF_vs_V=report['circulation']['paired']['N-V']['rf']['ci'][1]<0,
        matched_RF_vs_C=report['circulation']['paired']['N-C']['rf']['ci'][1]<0,
        pooled_T2=report['all']['paired']['N-C']['F1']['ci'][0]>=-.02,
        other_RF=all(report[c]['paired']['N-C']['rf']['ci'][1]<=.02 for c in CONDS if c!='circulation'))
    (OUT/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    figure(report,[r for r in rows if all(r[a]['status'] in OK for a in ARMS)])
