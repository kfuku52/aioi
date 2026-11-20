"""Inventory, paired stratified estimates and figures for both experiments."""
from collections import Counter,defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import statistics
import sys
import numpy as np

from study import HERE,ROOT,OUT,METHODS,sha,triple
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import cbook

ARMS=[*METHODS,'three']
CONDITIONS=['reversible','circulation','alternate_GT','alternate_CG','gc_shift']
def load(name):
    return list(map(json.loads,gzip.open(OUT/(name+'.jsonl.gz'),'rt')))

def verify(stage):
    r=json.loads((OUT/(stage+'-receipt.json')).read_text())
    assert sha(OUT/(stage+'.jsonl.gz'))==r['inputs'] and sha(OUT/(stage+'-results.jsonl.gz'))==r['results']
    assert r['study']==sha(HERE/'study.py') and r['design']==sha(HERE/'design.md')
    inputs={c['family']:c for c in load(stage)}
    rows=load(stage+'-results')
    assert len({r['family'] for r in rows})==len(rows)==len(inputs)
    for r in rows:
        c=inputs[r['family']]
        assert r['truth_T2']==c['truth_T2'] and r['seed']==c['seed']
        if stage=='gate' or r['status']!='success':continue
        for arm,v in r['methods'].items():
            if v['status']!='success' or arm=='pulse':continue
            assert v['cost']['rss']>0 and v['cost']['wall']>0 and v['cost']['cpu']>0
            assert (0<=v['rf']<=1 and v['root'] in (0,1))
            if 'terminal' in v:
                assert v['terminal']['status']=='complete' and v['terminal']['selection_joint']+1e-7>=v['terminal']['initial_best_root_joint']
    return rows

def score(t):
    tp,fp,fn=t
    return float(2*tp/(2*tp+fp+fn)) if 2*tp+fp+fn else None

def boot(rows):
    groups=defaultdict(list)
    for i,r in enumerate(rows):
        groups[r['condition'],r['generator'],r['regime'],r.get('population_size'),r.get('near')].append(i)
    rng=np.random.default_rng(202611202)
    return np.concatenate([rng.choice(v,(4000,len(v))) for _,v in sorted(groups.items())],axis=1)
def ci(arr):
    return list(map(float,np.quantile(arr,[.025,.975])))

def measures(rows,arm):
    keep=[r for r in rows if r.get('methods',{}).get(arm,{}).get('status')=='success']
    A=[r['methods'][arm] for r in keep]
    out=dict(n=len(keep),planned=len(rows),status=dict(Counter(r.get('methods',{}).get(arm,{}).get('status','missing') for r in rows)))
    if not A:return out
    for field in ['root','rf']:
        out[field]=float(np.mean([a[field] for a in A]))
    for metric in ['wall','cpu','rss']:
        out[metric]=statistics.median(r['cost'][metric] for r in A)/(2**20 if metric=='rss' else 1)
    for name in ['representative','mixed']:
        if name=='mixed' and 'mixed' not in A[0]:continue
        counts=Counter(); positives=correct_dir=rev=0
        for r,a in zip(keep,A):
            calls=a['pred']['T2'] if name=='representative' else a['mixed']
            truth=r['truth_T2']
            for i,v in enumerate(triple(truth,calls)):counts[i]+=v
            positives+=bool(calls)
            y={tuple(tuple(c) for c in json.loads(z)[2:]) for z in calls}
            x={tuple(tuple(c) for c in json.loads(z)[2:]) for z in truth}
            correct_dir+=bool(x&y)
            rev+=any(k[::-1] in y for k in x)
        t=[counts[i] for i in range(3)]
        out[name]=dict(T2=t,F1=score(t),positive=positives,direction=correct_dir,reversed=rev)
    return out

def cycle_group(rows):
    arms={m:measures(rows,m) for m in ARMS}
    paired=[r for r in rows if all(r.get('methods',{}).get(m,{}).get('status')=='success' for m in ['aioi_DTLX','three'])]
    nonfinal=[r for r in paired if any(r['fixed'].get(a,{}).get('status')!='success' for a in ['one','three'])]
    fixed=[r for r in paired if r not in nonfinal]
    assert paired and fixed
    b=boot(paired); bf=boot(fixed)
    before=[r['methods']['aioi_DTLX'] for r in paired];after=[r['methods']['three'] for r in paired]
    delta=np.array([v['root']-u['root'] for u,v in zip(before,after)])
    fix=np.array([r['fixed']['three']['root']-r['fixed']['one']['root'] for r in fixed])
    dt=np.array([triple(r['truth_T2'],v['mixed']) for r,v in zip(paired,after)])
    db=np.array([triple(r['truth_T2'],u['mixed']) for r,u in zip(paired,before)])
    def scores(mat):
        obs=mat[b].sum(axis=1)
        den=2*obs[:,0]+obs[:,1]+obs[:,2]
        return np.divide(2*obs[:,0],den,out=np.full(len(obs),np.nan),where=den>0)
    diff=scores(dt)-scores(db); finite=diff[np.isfinite(diff)]
    drf=np.array([v['rf']-u['rf'] for u,v in zip(before,after)])
    cost={k:statistics.median(v['cost'][k]/u['cost'][k] for u,v in zip(before,after)) for k in ('wall','cpu','rss')}
    return dict(arms=arms,n=len(paired),delta=float(delta.mean()),ci=ci(delta[b].mean(1)),
                gains=int(sum(delta==1)),losses=int(sum(delta==-1)),
                fixed=dict(n=len(fixed),one=statistics.mean(r['fixed']['one']['root'] for r in fixed),
                   three=statistics.mean(r['fixed']['three']['root'] for r in fixed),delta=float(fix.mean()),ci=ci(fix[bf].mean(1))),
                root_report_only={
                    'additional_wall':statistics.median(r['fixed']['three']['cost']['wall'] for r in fixed),
                    'combined_wall':statistics.median(r['methods']['aioi_DTLX']['cost']['wall']+r['fixed']['three']['cost']['wall'] for r in fixed),
                    'paired_wall_ratio':statistics.median(1+r['fixed']['three']['cost']['wall']/r['methods']['aioi_DTLX']['cost']['wall'] for r in fixed)},
                cost_ratios=cost,rf_ci=ci(drf[b].mean(1)),mixed_T2_F1_ci=ci(finite) if finite.size else None)

def fig(g,results,cr):
    fig,ax=plt.subplots(1,3,figsize=(13.5,4.05),layout='constrained')
    colors=['#49657a','#c35d31'];x=np.arange(3)
    for i,a in enumerate(('base','candidate')):
        vals=[g['summary'][s][a]['F1'] for s in ('replacement','additive')]
        vals.append(g['summary']['vertical'][a]['positive']/108)
        ax[0].bar(x+(i-.5)*.31,vals,width=.31,color=colors[i],label=['DTLX','DTLX + pulse'][i])
    ax[0].set_xticks(x,['Replacement\nF1 ↑','Additive\nF1 ↑','Vertical\nFPR ↓']);ax[0].set_ylim(0,1)
    ax[0].set_title('A   Known rooted genealogy',loc='left')
    ax[0].legend(frameon=False,fontsize=8)
    x=np.arange(5)
    for i,arm in enumerate(['aioi_DTLX','three']):
        vals=[results[c]['arms'][arm]['root'] for c in CONDITIONS]
        ax[1].bar(x+(i-.5)*.34,vals,width=.34,color=colors[i],label=['One cycle','Three cycles'][i])
    ax[1].set_xticks(x,['Rev.','Original','Alt. 1','Alt. 2','GC shift']);ax[1].set_ylim(0,1)
    ax[1].set_title('B   Correct root fraction ↑',loc='left');ax[1].legend(frameon=False,fontsize=8)
    times=[[r['methods'][arm]['cost']['wall'] for r in cr if r.get('methods',{}).get(arm,{}).get('status')=='success'] for arm in ['aioi_DTLX','three']]
    stats=[cbook.boxplot_stats(v,whis=1.5)[0] for v in times]
    bp=ax[2].bxp(stats,showfliers=False,patch_artist=True)
    for patch,c in zip(bp['boxes'],colors):patch.set_facecolor(c)
    for m in bp['medians']:m.set_color('black')
    ax[2].set_ylim(0,max(s['whishi'] for s in stats)*1.055)
    ax[2].set_xticks([1,2],['One cycle','Three cycles'])
    ax[2].set_title('C   Search wall time (s) ↓',loc='left')
    for a in ax:
        a.spines[['top','right']].set_visible(False)
    for ext in ['pdf','png']:fig.savefig(OUT/('comparison.'+ext),dpi=155)
    plt.close(fig)

def main():
    gate=verify('gate'); normal=verify('search');cycles=verify('cycles')
    allseeds=[r['seed'] for r in gate+normal+cycles]
    assert len(set(allseeds))==len(allseeds)==1188
    prior=list(map(json.loads,gzip.open(ROOT/'docs/validation/nonreversible-nni-20261120/inputs.jsonl.gz','rt')))
    assert not set(allseeds).intersection(r['history_seed'] for r in prior)
    current_cells={c:cycle_group([r for r in cycles if r['condition']==c]) for c in CONDITIONS}
    current_cells.update(all=cycle_group(cycles),alternates=cycle_group([r for r in cycles if r['condition'].startswith('alternate')]))
    g=json.loads((OUT/'gate-decision.json').read_text())
    primary=current_cells['alternates']
    criteria=(primary['ci'][0]>0 and all(current_cells[c]['delta']>=-.02 for c in ('circulation','reversible','gc_shift')))
    groups={mech:{arm:measures([r for r in normal if r['condition']==mech],arm) for arm in METHODS}
            for mech in ['vertical','replacement','additive']}
    if g['proceed']: raise RuntimeError('Report independent replacement candidate results as well')
    counts={}
    for mech in groups:
        change=Counter()
        for r in gate:
            if r['condition']!=mech:continue
            for z in r['candidate'].get('pulse',[]):
                change['correct' if z in r['truth_T2'] else 'wrong','already' if z in r['base'] else 'new']+=1
        counts[mech]={'_'.join(k):v for k,v in change.items()}
    fixed_status=Counter(x.get('status','missing') for r in cycles for x in [r.get('fixed',{}).get('one',{}),r.get('fixed',{}).get('three',{})])
    all_methods=Counter(v['status'] for r in normal+cycles for v in r.get('methods',{}).values())
    artifact=dict(cycles=current_cells,search=groups,cycle_root_criteria=bool(criteria),pulse_proceed=g['proceed'],
                  pulse_details=counts,normal_inventory=dict(all_methods),fixed_inventory=dict(fixed_status))
    (OUT/'summary.json').write_text(json.dumps(artifact,indent=2,allow_nan=False)+'\n')
    fig(g,current_cells,cycles)
    return artifact
if __name__=='__main__':main()
