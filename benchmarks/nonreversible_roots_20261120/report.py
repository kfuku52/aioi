"""Paired generator/regime-stratified intervals and the registered study figure."""
import json
from collections import Counter,defaultdict
from statistics import median
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from compare import ARMS, OUT, lines

METRICS=('root','f1','fp100','negative_fpr')
CONDS=('reversible','circulation','gc_shift')

def score(array):
    # Last dimension = root credit, TP, FP, FN, negative family, false-call negative.
    s=array.sum(axis=-2)
    root,tp,fp,fn,negative,false=np.moveaxis(s,-1,0)
    return np.stack([root/array.shape[-2],2*tp/np.maximum(1,2*tp+fp+fn),fp*100/array.shape[-2],
                     false/np.maximum(1,negative)],axis=-1)

def summarize(rows,condition):
    group=[r for r in rows if r['condition']==condition and r['status']=='success']
    cells=defaultdict(list)
    for i,r in enumerate(group):
        cells[(r['regime'],r['generator'])].append(i)
    rng=np.random.default_rng(370103)
    draws=np.concatenate([rng.choice(ids,(2000,len(ids)),replace=True) for ids in cells.values()],axis=1)
    out={'n':len(group),'arms':{},'paired':{},'negative':sum(r['positives']==0 for r in group),
         'available':sum(r['arms']['joint']['available'] for r in group)}
    boots={};est={}
    for arm in ARMS:
        data=np.array([[r['arms'][arm]['root'],*r['arms'][arm]['T2'],r['positives']==0,
                     r['positives']==0 and r['arms'][arm]['T2'][1]>0] for r in group],dtype=float)
        est[arm]=score(data)
        boots[arm]=score(data[draws])
        out['arms'][arm]=dict(zip(METRICS,est[arm]))
        out['arms'][arm].update(T2=data[:,1:4].sum(axis=0).astype(int).tolist(),
             ci=dict(zip(METRICS,np.quantile(boots[arm],[.025,.975],axis=0).T.tolist())))
    for arm in ARMS[1:]:
        delta=est[arm]-est['reconciliation']
        diff=boots[arm]-boots['reconciliation']
        out['paired'][arm]={m:[x,*np.quantile(diff[:,i],[.025,.975])] for i,(m,x) in enumerate(zip(METRICS,delta))}
    return out

def figure(by,rows):
    fig,axes=plt.subplots(2,2,figsize=(10.8,7.5),layout='constrained')
    colors=('#4c6172','#d78a32','#007d78')
    for ax,metric,title in zip(axes.flat,METRICS[:3],('A   Correct gene-tree root (%) ↑','B   Directed transfer F1 (%) ↑','C   False directed calls per 100 families ↓')):
        for j,arm in enumerate(ARMS):
            centers=[];low=[];high=[]
            for condition in CONDS:
                vals=by[condition]['arms'][arm]
                factor=1 if metric=='fp100' else 100
                v=vals[metric]*factor
                centers.append(v)
                lo,hi=np.array(vals['ci'][metric])*factor
                low.append(max(0,v-lo));high.append(max(0,hi-v))
            x=np.arange(3)+(j-1)*.21
            ax.bar(x,centers,width=.195,color=colors[j],label=('Reconciliation','Sequence','Joint')[j])
            ax.errorbar(x,centers,[low,high],fmt='none',ecolor='#273237',capsize=2,linewidth=1)
        ax.set_xticks(range(3),('Reversible','Non-reversible','GC shift'))
        ax.set_title(title,loc='left',fontsize=11)
        if metric=='root':ax.legend(fontsize=8,loc='lower right')
    ax=axes[1,1]
    timings=[[r['arms'][arm]['cost']['wall']*1000 for r in rows if r['status']=='success'] for arm in ARMS]
    boxes=ax.boxplot(timings,showfliers=False,patch_artist=True,whis=1.5,
                     medianprops={'color':'black'},widths=.5)
    for patch,color in zip(boxes['boxes'],colors):patch.set_facecolor(color)
    top=max(max(w.get_ydata()) for w in boxes['whiskers'])
    ax.set_ylim(0,top*1.05)
    ax.set_xticks([1,2,3],['Reconciliation','Sequence','Joint'])
    ax.set_title('D   Fixed-state reporting wall time (ms) ↓',loc='left',fontsize=11)
    for ax in axes.flat:
        ax.spines[['right','top']].set_visible(False);ax.set_axisbelow(True);ax.grid(axis='y',alpha=.2)
    fig.savefig(OUT/'comparison.png',dpi=160);fig.savefig(OUT/'comparison.pdf');plt.close(fig)

if __name__=='__main__':
    rows=list(lines(OUT/'families.jsonl.gz'))
    by={c:summarize(rows,c) for c in CONDS}
    good=[r for r in rows if r['status']=='success']
    time={arm:{k:median(r['arms'][arm]['cost'][k] for r in good) for k in ('wall','cpu','rss')} for arm in ARMS}
    delta={k:median(r['arms']['joint']['cost'][k]-r['arms']['reconciliation']['cost'][k] for r in good)
           for k in ('wall','cpu','rss')}
    summary=dict(statuses=dict(Counter(r['status'] for r in rows)),by_condition=by,report_time=time,
            paired_extra=delta, median_search_s=median(r['search_cost']['wall'] for r in good))
    full=json.loads((OUT/'timing.json').read_text())
    timed=[r for r in full['rows'] if r['status']=='success']
    rng=np.random.default_rng(370102)
    ix=rng.integers(len(timed),size=(5000,len(timed)))
    comparison={}
    for metric in ('wall','cpu','rss'):
        times=np.array([[np.mean([rep[metric] for rep in r[arm]]) for arm in ('reconciliation','joint')] for r in timed])
        relative=100*(times[:,1]/times[:,0]-1)
        comparison[metric]=dict(median_family_means=np.median(times,axis=0).tolist(),
            median_paired_delta=np.median(times[:,1]-times[:,0]),median_paired_percent=np.median(relative),
            paired_percent_ci=np.quantile(np.median(relative[ix],axis=1),[.025,.975]).tolist())
    summary['full_search_timing']=dict(statuses=full['statuses'],pairs=len(timed),resources=comparison)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    figure(by,rows)
    for c,b in by.items():
        print(c,b['n'],b['negative'],b['available'])
        for a,v in b['arms'].items():print(a,*[round(v[k],4) for k in METRICS],v['T2'])
        print('joint-rec',b['paired']['joint'])
    print('time',time,delta)
