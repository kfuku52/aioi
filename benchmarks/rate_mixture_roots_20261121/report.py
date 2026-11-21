"""Summarize matched roots, directed events and per-process resource measurements."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path

from panel import OUT,TYPES,records
from compare import ARMS
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

def f1(counts):
    t,p,n=counts.T
    return np.divide(2*t,2*t+p+n,out=np.full_like(t,np.nan,dtype=float),where=2*t+p+n>0)

def interval(vals):
    return np.nanquantile(vals,[.025,.975]).tolist()

def summary(rows):
    assert rows
    strata=defaultdict(list)
    for i,r in enumerate(rows):strata[r['generator'],r['regime'],r['condition']].append(i)
    rng=np.random.default_rng(870031)
    index=np.concatenate([rng.choice(v,size=(4000,len(v))) for v in strata.values()],axis=1)
    result={'pairs':len(rows),'arms':{}}
    samples=[]
    for arm in ARMS:
        a=[r['arms'][arm] for r in rows]
        roots=np.array([x['root'] for x in a]);counts=np.array([x['T2'] for x in a])
        boot=roots[index].mean(axis=1),f1(counts[index].sum(axis=1))
        samples.append(boot)
        stats=dict(root_count=int(roots.sum()),root=float(roots.mean()),root_ci=interval(boot[0]),
                   f1=float(f1(counts.sum(axis=0))),f1_ci=interval(boot[1]),counts=counts.sum(axis=0).tolist(),
                   rf=float(np.mean([x['rf'] for x in a])))
        for stat in ('wall','cpu','rss'):
            stages={}
            for phase in ('setup','profile','decode','after_fit','end_to_end'):
                values=[]
                for r,x in zip(rows,a):
                    costs=[*r['setup_cost'].values(),x['profile'],x['decode']]
                    selected={'setup':costs[:-2],'profile':costs[-2:-1],'decode':costs[-1:],
                              'after_fit':costs[-2:],'end_to_end':costs}[phase]
                    values.append((max if stat=='rss' else sum)(y[stat] for y in selected))
                stages[phase]=float(np.median(values))
            stats[stat]=stages
        result['arms'][arm]=stats
    base,joint=(result['arms'][k] for k in ARMS)
    for i,k in enumerate(('root','f1')):
        result[k+'_delta']=joint[k]-base[k]
        result[k+'_delta_ci']=interval(samples[1][i]-samples[0][i])
    diff=[r['arms']['joint']['root']-r['arms']['reconciliation']['root'] for r in rows]
    result.update(root_gained=diff.count(1),root_lost=diff.count(-1),
                  true_edge_available=sum(r['true_edge_available'] for r in rows),
                  changed_root=sum(r['arms']['joint']['split']!=r['arms']['reconciliation']['split'] for r in rows),
                  changed_calls=sum(Counter(r['arms']['joint']['calls'])!=Counter(r['arms']['reconciliation']['calls']) for r in rows),
                  wall_profile_delta_median=float(np.median([r['arms']['joint']['profile']['wall']-
                    r['arms']['reconciliation']['profile']['wall'] for r in rows])))
    return result

def draw(valid,result,dest):
    colors=['#536c87','#c26d35']
    fig,axes=plt.subplots(2,3,figsize=(10.4,6.6),layout='constrained')
    labels=['DNA · 3 cycles','Protein · NQ.PFAM','Codon · synonymous cycle']
    for k,metric,ylabel in [(0,'root','Correct root fraction ↑'),(1,'f1','Directed transfer micro-F1 ↑')]:
        for j,dt in enumerate(TYPES):
            if not valid[dt]:continue
            ax=axes[k,j];s=result[dt]
            for i,arm in enumerate(ARMS):
                xpos=np.arange(3)+(i-.5)*.27
                for x,which in zip(xpos,('all','directional','reversible')):
                    if not s.get(which):continue
                    a=s[which]['arms'][arm];v=a[metric];lo,hi=a[metric+'_ci']
                    ax.vlines(x,lo,hi,color=colors[i],linewidth=2)
                    ax.scatter(x,v,color=colors[i],s=32)
            ax.set(ylim=(-.02,1.02),xticks=range(3),xticklabels=['All','Directional','Reversible'])
            if k==0:ax.set_title(labels[j])
            if j==0:ax.set_ylabel(ylabel)
            ax.grid(axis='y',alpha=.22)
    fig.legend(handles=[Patch(color=c,label=k) for c,k in zip(colors,['Reconciliation','Sequence + reconciliation'])],
               loc='outside lower center',ncol=2,frameon=False)
    fig.savefig(dest/'accuracy.png',dpi=170);fig.savefig(dest/'accuracy.pdf');plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(9,2.65),layout='constrained')
    for ax,metric,scale,title in zip(axs,('root','f1'),(100,1),('Root accuracy difference (pp)','Directed F1 difference')):
        ax.axvline(0,color='#727a82',linewidth=1,linestyle='--')
        for y,dt in enumerate(TYPES):
            s=result[dt]['all']
            if not s:continue
            lo,hi=np.array(s[metric+'_delta_ci'])*scale
            ax.hlines(y,lo,hi,color='#34536a',linewidth=2)
            ax.scatter(s[metric+'_delta']*scale,y,s=44,color='#34536a',zorder=3)
        ax.set_yticks(range(3),['DNA','Protein','Codon'])
        ax.set_ylim(2.5,-.5)
        ax.set_xlim(-max(abs(x) for x in ax.get_xlim()),max(abs(x) for x in ax.get_xlim()))
        ax.set_title(title);ax.grid(axis='x',alpha=.18)
        ax.set_xlabel('← Reconciliation better     Joint better →',fontsize=9)
    fig.savefig(dest/'paired-differences.png',dpi=180);fig.savefig(dest/'paired-differences.pdf');plt.close(fig)
    fig,axs=plt.subplots(2,3,figsize=(10.4,6.6),layout='constrained')
    for j,dt in enumerate(TYPES):
        for k,(metric,factor,ylabel) in enumerate([('wall',1,'Root profile wall (s) ↓'),('rss',2**20,'Root profile peak RSS (MiB) ↓')]):
            ax=axs[k,j]
            groups=[[r['arms'][arm]['profile'][metric]/factor for r in valid[dt]] for arm in ARMS]
            b=ax.boxplot(groups,showfliers=False,whis=1.5,patch_artist=True,widths=.48,medianprops={'color':'black'})
            for patch,col in zip(b['boxes'],colors):patch.set_facecolor(col)
            high=max(max(w.get_ydata()) for w in b['whiskers'])
            ax.set_ylim(0,max(high*1.08,.001));ax.set_xticks([1,2],['Reconciliation','Joint'])
            if k==0:ax.set_title(labels[j])
            if j==0:ax.set_ylabel(ylabel)
            ax.grid(axis='y',alpha=.22)
    fig.savefig(dest/'resources.png',dpi=170);fig.savefig(dest/'resources.pdf');plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('rows',type=Path);p.add_argument('--dest',type=Path,default=OUT)
    a=p.parse_args();a.dest.mkdir(exist_ok=True,parents=True)
    rows=records(a.rows);result={};valid={}
    for dt in TYPES:
        group=[r for r in rows if r['type']==dt]
        assert len(group)==len({r['family'] for r in group})==120
        sub=valid[dt]=[r for r in group if all(r['arms'].get(k,{}).get('status')=='success' for k in ARMS)]
        assert all(r['identical_primary_and_per_edge_reconciliation'] for r in sub)
        r=result[dt]={'attempted':len(group),'setup':dict(Counter(c['setup'] for c in group)),
                      'status':{k:dict(Counter(c['arms'].get(k,{}).get('status','missing') for c in group)) for k in ARMS}}
        for cond in ('all','directional','reversible'):
            matched=[c for c in sub if cond=='all' or c['condition']==cond]
            r[cond]=summary(matched) if matched else None
        r['qualifies']=bool(sub and r['all']['root_delta_ci'][0]>0 and r['all']['f1_delta']>=0
                            and r['reversible']['root_delta']>=-.05-1e-12)
    (a.dest/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    draw(valid,result,a.dest)
if __name__=='__main__':main()
