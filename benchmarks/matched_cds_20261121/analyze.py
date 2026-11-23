"""Paired cross-representation estimates and figures for the same-CDS study."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path

from run import ARMS, OUT, SOURCE, STARTS, TYPES, records, rows_by_family, sha
from trees import parse, summary
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

LABELS={'dna':'DNA','aa':'Protein','codon':'Codon'}
ARM_LABELS={'reconciliation':'Reconciliation','joint':'Sequence + reconciliation'}
COLORS=('#526f89','#c06b36')
CONTRASTS=(('codon','dna'),('codon','aa'),('dna','aa'))
STATES=('success','partial','failed','timeout','missing')

def f1(counts):
    tp,fp,fn=counts.T
    den=2*tp+fp+fn
    return np.divide(2*tp,den,out=np.full(np.shape(den),np.nan),where=den>0)

def ci(boots):
    low,high=np.nanquantile(boots,[.025,.975])
    return [float(low),float(high)]

def paired_index(rows):
    strata=defaultdict(list)
    for i,row in enumerate(rows):
        strata[row['generator'],row['regime'],row['condition']].append(i)
    rng=np.random.default_rng(773324)
    return np.concatenate([rng.choice(indices,size=(4000,len(indices)))
                           for _,indices in sorted(strata.items())],axis=1)

def time_cost(row,arm):
    setup=list(row['setup_cost'].values())
    a=row['arms'][arm]
    return {k:(max if k=='rss' else sum)(part[k] for part in [*setup,a['profile'],a['decode']])
            for k in ('wall','cpu','rss')}

def complete(workflows):
    return all(workflows[dt]['result']['setup']=='success'
               and all(workflows[dt]['result']['arms'][arm]['status']=='success' for arm in ARMS) for dt in TYPES)

def outcomes(families):
    if not families:return None
    rows=[f['dna']['result'] for f in families]
    indices=paired_index(rows)
    estimates={}; draws={}; wall_times={}
    for dt in TYPES:
        fitted=[f[dt]['result'] for f in families]
        estimates[dt]={}
        for arm in ARMS:
            data=[r['arms'][arm] for r in fitted]
            roots=np.array([a['root'] for a in data])
            counts=np.array([a['T2'] for a in data])
            rf=np.array([a['rf'] for a in data])
            costs=[time_cost(r,arm) for r in fitted]
            boot={'root':roots[indices].mean(axis=1),'f1':f1(counts[indices].sum(axis=1)),
                  'rf':rf[indices].mean(axis=1)}
            estimates[dt][arm]=dict(root_count=int(roots.sum()),root=float(roots.mean()),f1=float(f1(counts.sum(axis=0))),
                counts=counts.sum(axis=0).tolist(),rf=float(rf.mean()),ci={m:ci(b) for m,b in boot.items()},
                cost={m:float(np.median([c[m] for c in costs])) for m in ('wall','cpu','rss')},
                root_wall=float(np.median([a['profile']['wall'] for a in data])))
            draws[dt,arm]=boot
            wall_times[dt,arm]=np.array([c['wall'] for c in costs])
    def delta(left,right):
        a,b=estimates[left[0]][left[1]],estimates[right[0]][right[1]]
        result={m:[a[m]-b[m],*ci(draws[left][m]-draws[right][m])] for m in ('root','f1','rf')}
        ratios=wall_times[left]/wall_times[right]
        result['paired_wall_ratio']=[float(np.median(ratios)),*ci(np.median(ratios[indices],axis=1))]
        return result
    between={arm:{left+'-'+right:delta((left,arm),(right,arm)) for left,right in CONTRASTS} for arm in ARMS}
    within={dt:delta((dt,'joint'),(dt,'reconciliation')) for dt in TYPES}
    return dict(n=len(rows),estimates=estimates,between=between,within=within)

def inventory(data):
    result={}
    for dt in TYPES:
        rows=[f[dt]['result'] for f in data.values()]
        d={'setup':Counter(r['setup'] for r in rows)}
        d.update({arm:Counter(r['arms'].get(arm,{}).get('status','missing') for r in rows) for arm in ARMS})
        result[dt]={phase:{k:counts[k] for k in STATES} for phase,counts in d.items()}
    return result

def verify(c,r):
    assert all(r[k]==c[k] for k in ('family','condition','seed','generator','regime'))
    true=summary(parse(c['true_tree']));t=Counter(c['truth'])
    for arm,v in r['arms'].items():
        if v['status']!='success':continue
        p=Counter(v['calls'])
        assert v['T2']==[sum((t&p).values()),sum((p-t).values()),sum((t-p).values())]
        observed=summary(parse(v['tree']))
        assert v['root']==int(true[3]==observed[3]) and v['rf']==len(true[2]^observed[2])/(2*len(true[2]))
    if all(r['arms'].get(arm,{}).get('status')=='success' for arm in ARMS):
        assert r['identical_primary_and_per_edge_reconciliation']

def figures(stats,matched,dest):
    overall=stats['common']['all'];n=overall['n']
    fig,axs=plt.subplots(1,2,figsize=(8.5,2.9),layout='constrained')
    for ax,metric,title in zip(axs,('root','f1'),('Correct root fraction ↑','Directed transfer micro-F1 ↑')):
        for j,dt in enumerate(TYPES):
            for i,arm in enumerate(ARMS):
                r=overall['estimates'][dt][arm];y=j+(i-.5)*.22
                ax.hlines(y,*r['ci'][metric],color=COLORS[i],linewidth=2)
                ax.scatter(r[metric],y,color=COLORS[i],s=36)
        ax.set_title(title);ax.set_xlim(0,1);ax.set_yticks(range(3),[LABELS[dt] for dt in TYPES]);ax.set_ylim(2.5,-.5)
        ax.grid(axis='x',alpha=.25)
    fig.suptitle(f'Same coding alignment and starting tree · {n} paired families')
    fig.legend(handles=[Patch(color=col,label=ARM_LABELS[arm]) for arm,col in zip(ARMS,COLORS)],
               loc='outside lower center',ncol=2,frameon=False)
    for ext in ('png','pdf'):fig.savefig(dest/f'accuracy.{ext}',dpi=175)
    plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(9.2,3.25),layout='constrained')
    for ax,metric,title,scale in zip(axs,('root','f1'),('Root accuracy difference (pp)','Directed F1 difference'),(100,1)):
        ax.axvline(0,color='#767b80',lw=1,ls='--')
        for j,(left,right) in enumerate(CONTRASTS):
            for i,arm in enumerate(ARMS):
                v,lo,hi=np.array(overall['between'][arm][left+'-'+right][metric])*scale
                y=j+(i-.5)*.22;ax.hlines(y,lo,hi,color=COLORS[i],linewidth=2);ax.scatter(v,y,color=COLORS[i],s=34)
        maxval=max(abs(x) for x in ax.get_xlim());ax.set_xlim(-maxval,maxval)
        ax.set_yticks(range(3),[f'{LABELS[l]} − {LABELS[r]}' for l,r in CONTRASTS]);ax.set_ylim(2.5,-.5)
        ax.set_title(title);ax.grid(axis='x',alpha=.2)
        ax.set_xlabel('← Second better     First better →')
    fig.legend(handles=[Patch(color=col,label=ARM_LABELS[arm]) for arm,col in zip(ARMS,COLORS)],
               loc='outside lower center',ncol=2,frameon=False)
    for ext in ('png','pdf'):fig.savefig(dest/f'contrasts.{ext}',dpi=175)
    plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(8.6,3.4),layout='constrained')
    xs=np.arange(3)
    for ax,metric,scale,title in zip(axs,('wall','rss'),(1,2**20),('End-to-end wall (s) ↓','Peak process RSS (MiB) ↓')):
        high=0
        for i,arm in enumerate(ARMS):
            groups=[[time_cost(f[dt]['result'],arm)[metric]/scale for f in matched] for dt in TYPES]
            box=ax.boxplot(groups,positions=xs+(i-.5)*.34,widths=.29,whis=1.5,showfliers=False,
                           patch_artist=True,medianprops={'color':'black'})
            for patch in box['boxes']:patch.set_facecolor(COLORS[i])
            high=max(high,max(max(whisker.get_ydata()) for whisker in box['whiskers']))
        ax.set_xticks(xs,[LABELS[dt] for dt in TYPES]);ax.set_xlim(-.6,2.6);ax.set_ylim(0,high*1.08)
        ax.set_title(title);ax.grid(axis='y',alpha=.25)
    fig.legend(handles=[Patch(color=col,label=ARM_LABELS[arm]) for arm,col in zip(ARMS,COLORS)],
               loc='outside lower center',ncol=2,frameon=False)
    for ext in ('png','pdf'):fig.savefig(dest/f'resources.{ext}',dpi=175)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path,nargs='?',default=OUT)
    d=p.parse_args().directory
    meta=json.loads((d/'manifest.json').read_text());receipt=json.loads((d/'receipt.json').read_text())
    assert receipt['manifest']==sha(d/'manifest.json') and receipt['results']==sha(d/'executions.jsonl.gz')
    cases=rows_by_family(SOURCE/'inputs.jsonl.gz')
    raw=records(d/'executions.jsonl.gz'); unique={r['input']:r for r in raw}
    assert len(unique)==len(raw)==receipt['unique'] and set(unique)=={p['input'] for p in meta['plan']}
    all_rows={s:defaultdict(dict) for s in STARTS}
    for p in meta['plan']:
        job=unique[p['input']];r=job['result']; assert r['type']==p['type'] and r['family']==p['family']
        all_rows[p['start']][p['family']][p['type']]=job
    for job in unique.values():verify(cases[job['result']['family']],job['result'])
    results={};matched={}
    for start,dataset in all_rows.items():
        assert dataset.keys()==cases.keys() and all(set(f)==set(TYPES) for f in dataset.values())
        matches=[v for _,v in sorted(dataset.items()) if complete(v)]
        matched[start]=matches; results[start]={'inventory':inventory(dataset)}
        for scope in ('all','directional','reversible'):
            g=[f for f in matches if scope=='all' or f['dna']['result']['condition']==scope]
            results[start][scope]=outcomes(g)
    (d/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    figures(results,matched['common'],d)
if __name__=='__main__':main()
