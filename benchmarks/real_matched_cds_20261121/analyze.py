"""Audit the full plan, summarize only paired calls and draw the empirical panels."""
from collections import Counter,defaultdict
import gzip
import hashlib
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/validation/real-matched-cds-20261121'
TYPES=('dna','aa','codon')
NAMES=dict(dna='DNA',aa='Protein',codon='Codon')
ARMS=('auto','joint')
COLORS=('#276782','#d98238')

def read(name):
    with gzip.open(OUT/name,'rt') as f:
        return list(map(json.loads,f))

def paired(r):
    return len(r['arms'])==2 and all(r['arms'][a]['status']=='success' for a in ARMS)

def compare(rows, measure):
    if not rows: return None
    a,b=np.array([[measure(r['arms'][arm]) for r in rows] for arm in ARMS],dtype=int)
    delta=b-a
    rng=np.random.default_rng(187378)
    ci=np.quantile(rng.choice(delta,(4000,len(delta)),replace=True).mean(axis=1),[.025,.975])
    return dict(n=len(a),auto=int(sum(a)),joint=int(sum(b)),gains=int(sum(delta==1)),losses=int(sum(delta==-1)),
                difference=float(delta.mean()),ci=ci.tolist())

def resource(r,arm,field,full):
    costs=([*r['fit']['costs'].values()] if full else [])+[r['arms'][arm]['cost']]
    vals=[c[field] for c in costs]
    return max(vals)/2**20 if field=='rss' else sum(vals)

def summaries(rows):
    subsets={}
    common=set.intersection(*[{r['family'] for r in rows if r['condition']=='yeast' and r['type']==t and paired(r)} for t in TYPES])
    shared_plant=set.intersection(*[{r['family'] for r in rows if r['condition'].startswith('grass_') and r['matched'] and r['type']==t and paired(r)} for t in TYPES])
    for t in TYPES:
        good=[r for r in rows if r['type']==t and paired(r)]
        tests={}
        groups={
            'yeast':[r for r in good if r['condition']=='yeast'],
            'yeast_shared':[r for r in good if r['family'] in common],
            'grass_root':[r for r in good if r['condition']=='grass_control'],
            'transfer':[r for r in good if r['condition'].endswith('positive')],
            'vertical':[r for r in good if r['condition'].endswith('control')],
        }
        groups['shared_positive']=[r for r in good if r['family'] in shared_plant and r['condition']=='grass_positive']
        groups['shared_control']=[r for r in good if r['family'] in shared_plant and r['condition']=='grass_control']
        for name in ('grass_positive','grass_control','protein_positive','protein_control'):
            groups[name]=[r for r in good if r['condition']==name]
        for name,selection in groups.items():
            root=name in ('yeast','yeast_shared','grass_root')
            if root:
                measure=lambda arm: arm['agreement']
            elif name.endswith('positive') or name=='transfer':
                measure=lambda arm: arm['hgt']=='correct_direction'
            else:
                measure=lambda arm: arm['hgt']=='false_positive'
            result=compare(selection,measure)
            if result and root:
                eligible=[r for r in selection if r['arms']['auto']['available']]
                result.update(available=len(eligible),conditional=compare(eligible,measure),
                              changed=sum(r['arms']['auto']['split']!=r['arms']['joint']['split'] for r in selection),
                              tie_sensitivity=compare(selection,lambda a:a['agrees_with_any_tie']))
            if result and not root:
                result['outcomes']={a:dict(Counter(r['arms'][a]['hgt'] for r in selection)) for a in ARMS}
                result['changed']=[r['family'] for r in selection if r['arms']['auto']['hgt']!=r['arms']['joint']['hgt']]
            tests[name]=result
        tests['resources']={}
        for name in ('yeast','yeast_shared'):
            rr=groups[name]
            if rr:
                tests['resources'][name]={arm:{phase:{k:median(resource(r,arm,k,full) for r in rr) for k in ('wall','cpu','rss')}
                    for phase,full in [('total',True),('final',False)]} for arm in ARMS}
        subsets[t]=tests
    return subsets,common

def figures(s,rows,common):
    fig,axes=plt.subplots(1,3,figsize=(11,3.45),layout='constrained')
    for ax,key,title in zip(axes,('yeast','transfer','vertical'),
            ('Yeast WGD root agreement ↑','Directed natural HGT recovery ↑','Vertical controls with a transfer ↓')):
        for i,arm in enumerate(ARMS):
            vals=[100*s[t][key][arm]/s[t][key]['n'] if s[t][key] else np.nan for t in TYPES]
            bars=ax.bar(np.arange(3)+(i-.5)*.35,vals,.33,color=COLORS[i],zorder=2)
            for bar,t in zip(bars,TYPES):
                if s[t][key]:
                    ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+2,str(s[t][key][arm]),ha='center',fontsize=9)
        ax.set_xticks(range(3),[NAMES[t]+'\nn='+str(s[t][key]['n'] if s[t][key] else 0) for t in TYPES])
        ax.set_xlim(-.55,2.55)
        for j,t in enumerate(TYPES):
            if not s[t][key]:
                ax.text(j,4,'N/A',ha='center',color='#555555',fontsize=9)
        ax.set_ylim(0,110);ax.set_yticks([0,25,50,75,100]);ax.set_ylabel('Families (%)')
        ax.set_title(title,fontsize=11);ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2)
    fig.legend([Patch(color=c) for c in COLORS],['Default (reconciliation)','Joint (sequence + reconciliation)'],
               loc='outside lower center',ncol=2,frameon=False)
    for ext in ('png','pdf'): fig.savefig(OUT/f'accuracy.{ext}',dpi=180)
    plt.close(fig)
    if not common: return
    fig,axes=plt.subplots(1,3,figsize=(10,3.6),layout='constrained')
    for t,ax in zip(TYPES,axes):
        rr=[r for r in rows if r['family'] in common and r['type']==t]
        groups=[[resource(r,a,'wall',True) for r in rr] for a in ARMS]
        boxes=ax.boxplot(groups,showfliers=False,whis=1.5,patch_artist=True,
                         medianprops=dict(color='#202128',lw=1.5))
        for b,color in zip(boxes['boxes'],COLORS): b.set_facecolor(color)
        high=max(max(w.get_ydata()) for w in boxes['whiskers'])
        ax.set_ylim(0,1.06*high if high else 1)
        ax.set_xticks([1,2],['Default','Joint']);ax.set_ylabel('Wall time (s, lower is better)')
        ax.set_title(f'{NAMES[t]}  ·  n={len(rr)}');ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='y',alpha=.2)
    for ext in ('png','pdf'): fig.savefig(OUT/f'wall.{ext}',dpi=180)
    plt.close(fig)

def main():
    receipt=json.loads((OUT/'receipt.json').read_text())
    for key,name in [('inputs','inputs.jsonl.gz'),('results','results.jsonl.gz')]:
        assert receipt[key]==hashlib.sha256((OUT/name).read_bytes()).hexdigest()
    inputs=read('inputs.jsonl.gz');rows=read('results.jsonl.gz')
    plan={(r['family'],r['type']) for r in inputs}
    assert len(plan)==len(rows)==len(inputs) and {(r['family'],r['type']) for r in rows}==plan
    status=defaultdict(Counter)
    for r in rows:
        assert 'error' not in r
        skey=r['condition']+'/'+r['type']
        status[skey]['planned']+=1
        status[skey][r['fit']['status']]+=1
        for a in ARMS:
            status[skey][a+'_'+r['arms'].get(a,{'status':'not_run'})['status']]+=1
        if paired(r):
            assert r['arms']['auto']['common_sha']==r['arms']['joint']['common_sha']
    s,common=summaries(rows)
    figures(s,rows,common)
    index={(c['family'],c['type']):c for c in inputs}
    completion={}
    for t in TYPES:
        completion[t]={}
        for label,wanted in [('paired',True),('incomplete',False)]:
            cases=[index[r['family'],t] for r in rows if r['type']==t and r['condition']=='yeast' and paired(r)==wanted]
            if cases:
                completion[t][label]=dict(n=len(cases),median_tips=median(len(c['mapping']) for c in cases),
                    median_codon_columns=median(len(c['fasta'].splitlines()[1])//(1 if t=='aa' else 3) for c in cases))
    saved=dict(yeast_completion=completion,planned=len(rows),families=len({n for n,t in plan}),common_yeast=sorted(common),
               statuses=status,by_type=s)
    (OUT/'summary.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
