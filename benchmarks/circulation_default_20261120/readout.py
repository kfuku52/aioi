"""Registered accuracy contrasts and paired whole-process timing estimates."""
from collections import defaultdict
from pathlib import Path
import gzip
import json
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(__file__).resolve().parents[2]/'docs/validation/circulation-default-20261120'
CONDS=('reversible','circulation','off_axis','gc_shift')
ARMS=('reconciliation','auto','joint')

def bootstrap(rows,reps=2000):
    strata=defaultdict(list)
    for i,r in enumerate(rows):strata[r['generator'],r['regime']].append(i)
    rng=np.random.default_rng(370105)
    return np.concatenate([rng.choice(cell,(reps,len(cell))) for cell in strata.values()],axis=1)

def metrics(data):
    root,tp,fp,fn,positive_false=np.moveaxis(data.sum(axis=-2),-1,0)
    return np.stack([root/data.shape[-2],2*tp/np.maximum(1,2*tp+fp+fn),fp,positive_false],axis=-1)

def accuracy(rows):
    take=bootstrap(rows)
    scores={};boots={};out={}
    for arm in ARMS:
        data=np.array([[r[arm]['root'],*r[arm]['T2'],r['truth_T2']==0 and r[arm]['T2'][1]>0] for r in rows])
        scores[arm]=metrics(data);boots[arm]=metrics(data[take])
        out[arm]=dict(root=scores[arm][0],f1=scores[arm][1],T2=data[:,1:4].sum(axis=0).astype(int).tolist(),
                  false_call_negative_families=int(scores[arm][3]))
    for arm in ('auto','joint'):
        interval=np.quantile(boots[arm]-boots['reconciliation'],[.025,.975],axis=0)
        out[arm]['delta_root_pp_ci']=(100*interval[:,0]).tolist()
        out[arm]['delta_f1_pp_ci']=(100*interval[:,1]).tolist()
    return dict(n=len(rows),negative=sum(r['truth_T2']==0 for r in rows),arms=out)

def time_summary(rows,kind):
    take=bootstrap(rows)
    out={}
    for k in ('wall','cpu','rss'):
        data=np.array([[np.mean([x[k] for x in r[kind][a]]) if kind=='reporting' else r[kind][a][k]
                        for a in ('old','new')] for r in rows])
        delta=100*(data[:,1].sum()/data[:,0].sum()-1)
        ratio=100*(data[take,1].sum(axis=1)/data[take,0].sum(axis=1)-1)
        out[k]=dict(medians=np.median(data,axis=0).tolist(),totals=data.sum(axis=0).tolist(),
                    change_percent=delta,change_ci=np.quantile(ratio,[.025,.975]).tolist(),
                    median_paired_delta=np.median(data[:,1]-data[:,0]))
    return out

def figure(cells,rows):
    fig,axes=plt.subplots(1,2,figsize=(9,3.9),layout='constrained',gridspec_kw={'width_ratios':[1.7,1]})
    x=np.arange(4)
    ax=axes[0]
    for j,(arm,label,color) in enumerate((('reconciliation','Reconciliation','#677889'),('auto','New default','#137f75'))):
        ax.bar(x+(j-.5)*.34,[100*cells[c]['arms'][arm]['root'] for c in CONDS],width=.33,color=color,label=label)
    ax.set_xticks(x,['Reversible','Matched\ncirculation','Other\ncirculation','GC shift'])
    ax.set_ylabel('Correct root (%)  ↑');ax.set_ylim(0,100);ax.legend(frameon=False,fontsize=9)
    ax=axes[1]
    times=[[1000*np.mean([x['wall'] for x in r['reporting'][arm]]) for r in rows] for arm in ('old','new')]
    box=ax.boxplot(times,whis=1.5,showfliers=False,patch_artist=True)
    for patch,color in zip(box['boxes'],('#677889','#137f75')):patch.set_facecolor(color)
    for line in box['medians']:line.set_color('black')
    ax.set_ylim(0,1.05*max(max(w.get_ydata()) for w in box['whiskers']))
    ax.set_xticks([1,2],['Original','Optimised']);ax.set_ylabel('Joint reporting wall time (ms)  ↓')
    for ax in axes:
        ax.spines[['right','top']].set_visible(False)
        ax.set_axisbelow(True);ax.grid(axis='y',alpha=.2)
    fig.savefig(OUT/'comparison.png',dpi=160);fig.savefig(OUT/'comparison.pdf');plt.close(fig)

def main():
    with gzip.open(OUT/'families.jsonl.gz','rt') as f:all_rows=list(map(json.loads,f))
    rows=[r for r in all_rows if r['status']=='success'];timed=[r for r in rows if r['timed']]
    cells={c:accuracy([r for r in rows if r['condition']==c]) for c in CONDS}
    passed=len(rows)==432 and cells['circulation']['arms']['auto']['delta_root_pp_ci'][0]>0 and all(
        v['arms']['auto']['root']-v['arms']['reconciliation']['root']>=-.02 for c,v in cells.items() if c!='circulation')
    final=dict(n=len(rows),timed=len(timed),cells=cells,passed=bool(passed),reporting=time_summary(timed,'reporting'),
               ordinary=time_summary(timed,'ordinary'),max_abs_log_error=max(r['max_abs_log_error'] for r in rows),
               max_abs_weight_error=max(r['max_abs_weight_error'] for r in rows))
    (OUT/'summary.json').write_text(json.dumps(final,indent=2,allow_nan=False)+'\n')
    figure(cells,timed)
    print(json.dumps(final,indent=2))
if __name__=='__main__':main()
