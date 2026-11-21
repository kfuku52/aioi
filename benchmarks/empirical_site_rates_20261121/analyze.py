"""Audit all planned keys and draw the paired empirical site-rate comparison."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import sqlite3
from statistics import median
import sys
import zlib

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from experiment import BENCH, METHODS, SETTINGS, TYPES, keys, load_cases
from trees import parse, summary
sys.path.insert(0, str(BENCH / 'natural_hgt_20261111'))
from report_pilot import score as transfer_score

LABELS = ('Equal', '+I', '+G4', '+G4+I', '+R4', '+R4+I')
NAMES = {'dna':'DNA', 'aa':'Protein', 'codon':'Codon'}
ENDPOINTS = {'root':('yeast','Yeast reference root ↑'), 'split':('yeast','Yeast reference edge ↑'),
             'duplication':('yeast','Yeast duplication split ↑'),
             'recall':('grass_positive','Directed transfer recovery ↑'), 'fpr':('grass_control','Control families with transfer ↓')}
STATES = ('success','partial','timeout','failed','output-error','missing')


def evaluate(case, row):
    stages = row['stages']
    def resource(field):
        values = [s[field] for s in stages]
        if not values or None in values:
            return None
        return max(values)/2**20 if field == 'rss' else sum(values)
    out = dict(status=row['status'], wall=resource('wall'), cpu=resource('cpu'), rss=resource('rss'))
    if row['status'] != 'success':
        return out
    labels, _, edges, root = summary(parse(row['tree']))
    assert labels == set(case['mapping'])
    if case['condition'] == 'yeast':
        left = frozenset(case['target_split'])
        right = frozenset(labels - left)
        reference = min(tuple(sorted(left)), tuple(sorted(right)))
        duplication = False
        for signature in row['events']['D']:
            children, _ = json.loads(signature)
            duplication |= set(map(frozenset,children)) == {left,right}
        out.update(root=root == reference,
                   split=reference in edges or min(len(left),len(right)) == 1, duplication=duplication)
    else:
        calls = []
        for event in row['events']['T2']:
            donor, genes, ds, rs = json.loads(event)
            assert donor and genes and ds and rs
            calls.append(dict(genes=genes,donor=ds,recipient=rs))
        label = transfer_score(dict(case, gene_species=case['mapping']),
                               dict(status='success', method=row['method'], transfers=calls))
        out.update(hgt=label, recall=label=='correct_direction', fpr=label=='false_positive')
    return out


def save(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def compare(observations, families, arm1, arm2, metric):
    pairs = [(observations[(f,*arm1)], observations[(f,*arm2)]) for f in families]
    differences = np.array([int(b[metric])-int(a[metric]) for a,b in pairs if metric in a and metric in b])
    if not len(differences):
        return dict(paired=0, delta=None, low=None, high=None)
    rng = np.random.default_rng(81947)
    low,high = np.quantile(rng.choice(differences,(4000,len(differences))).mean(axis=1),[.025,.975])
    return dict(paired=len(differences), delta=differences.mean(), low=low, high=high)


def accuracy_plot(out, stats):
    lookup = {(r['type'],r['method'],r['setting'],r['endpoint']):r for r in stats}
    for metrics, name in [(('root','duplication'),'yeast'), (('recall','fpr'),'grass')]:
        fig, axes = plt.subplots(2,3, figsize=(14,7), layout='constrained', sharex=True, sharey=True)
        for i,metric in enumerate(metrics):
            for j,t in enumerate(TYPES):
                ax=axes[i,j]
                m=np.full((len(METHODS),len(SETTINGS)),np.nan)
                for y,method in enumerate(METHODS):
                    for x,s in enumerate(SETTINGS):
                        r=lookup[t,method,s,metric]
                        if r['complete']:
                            m[y,x]=r['hits']/r['complete']
                        ax.text(x,y,f"{r['hits']}/{r['complete']}" if r['complete'] else '—',
                                color='white' if m[y,x]>.53 else '#17212b',ha='center',va='center',fontsize=8)
                cmap='Blues'
                ax.imshow(m,vmin=0,vmax=1,cmap=cmap,aspect='auto')
                ax.set_facecolor('#ebecef')
                ax.set_xticks(range(6),LABELS,rotation=30,ha='right')
                ax.set_yticks(range(6),[s.replace('_',' ') for s in METHODS])
                ax.set_title(f'{NAMES[t]} · {ENDPOINTS[metric][1]}',fontsize=10)
        fig.supxlabel('Families meeting criterion / completed searches   ·   — no completed search',fontsize=10)
        for ext in ('png','pdf'):
            fig.savefig(out/f'{name}.{ext}',dpi=180)
        plt.close(fig)


def runtime_plot(out, observations, families):
    fig,axes=plt.subplots(3,1,figsize=(13,8),layout='constrained')
    colors=plt.get_cmap('viridis')(np.linspace(.12,.88,len(SETTINGS)))
    for t,ax in zip(TYPES,axes):
        upper=0.
        for m,method in enumerate(METHODS):
            for j,s in enumerate(SETTINGS):
                vals=[observations[f,t,method,s]['wall'] for f in families if observations[f,t,method,s]['status']=='success']
                if not vals: continue
                pos=m+(j-2.5)*.13
                b=ax.boxplot(vals,positions=[pos],widths=.12,whis=1.5,showfliers=False,patch_artist=True,
                             manage_ticks=False,medianprops=dict(color='black',lw=1))
                b['boxes'][0].set_facecolor(colors[j])
                upper=max(upper,max(w.get_ydata().max() for w in b['whiskers']))
        ax.set_ylim(0,max(1,upper*1.05))
        ax.set_ylabel(f'{NAMES[t]}\nWall time (s) ↓')
        ax.set_xlim(-.5,5.5)
        ax.set_xticks(range(6),[m.replace('_',' ') for m in METHODS])
    fig.legend([matplotlib.patches.Patch(color=c) for c in colors],LABELS,ncol=6,loc='outside lower center')
    for ext in ('png','pdf'):fig.savefig(out/f'wall.{ext}',dpi=180)
    plt.close(fig)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs',type=Path)
    ap.add_argument('study',type=Path)
    a=ap.parse_args()
    cases,_=load_cases(a.inputs)
    jobs=keys(cases)
    db=sqlite3.connect((a.study/'fits.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    assert db.execute('pragma integrity_check').fetchone()==('ok',)
    info=dict(db.execute('select name,value from metadata'))
    assert len(json.loads(info['qualification']))==18
    observations={}
    for f,t,m,s,stored_status,digest,blob in db.execute('select family,type,method,setting,status,digest,payload from fits'):
        raw=zlib.decompress(blob)
        assert hashlib.sha256(raw).hexdigest()==digest
        row=json.loads(raw)
        assert [row[k] for k in ('family','type','method','setting','status')]==[f,t,m,s,stored_status]
        observations[f,t,m,s]=evaluate(cases['empirical',f],row)
    assert set(observations)=={j[1:] for j in jobs}, 'study incomplete'
    out=a.study/'summary'
    out.mkdir(exist_ok=True)
    groups=defaultdict(list)
    for (_,f),case in sorted(cases.items()):
        groups[case['condition']].append(f)
    stats=[];counts=[];resources=[];deltas=[]
    for t,m,s in itertools.product(TYPES,METHODS,SETTINGS):
        id_=dict(type=t,method=m,setting=s)
        for group,fam in groups.items():
            rs=[observations[f,t,m,s] for f in fam]
            count=Counter(r['status'] for r in rs)
            assert set(count)<=set(STATES)
            counts.append(dict(**id_,cohort=group,planned=len(fam),**{k:count[k] for k in STATES}))
            for status,n in sorted(count.items()):
                subset=[r for r in rs if r['status']==status]
                for k in ('wall','cpu','rss'):
                    vals=[r[k] for r in subset if r[k] is not None]
                    resources.append(dict(**id_,cohort=group,status=status,resource=k,n=n,measured=len(vals),
                                          median=median(vals) if vals else None))
        for metric,(group,_) in ENDPOINTS.items():
            fam=groups[group]
            good=[observations[f,t,m,s][metric] for f in fam if metric in observations[f,t,m,s]]
            n=len(good); hits=sum(good)
            stats.append(dict(**id_,endpoint=metric,planned=len(fam),complete=n,hits=hits,
                              fraction=hits/n if n else None, lower_bound=hits/len(fam),upper_bound=(hits+len(fam)-n)/len(fam)))
            contrasts=[('site',(t,m,'equal'))] if s!='equal' else []
            contrasts += [('representation',(a,m,s)) for a in TYPES[:TYPES.index(t)]]
            contrasts += [('method',(t,a,s)) for a in METHODS[:METHODS.index(m)]]
            for kind,base in contrasts:
                deltas.append(dict(**id_,endpoint=metric,contrast=kind,base=' '.join(base),
                                   **compare(observations,fam,base,(t,m,s),metric)))
    with gzip.open(out/'families.csv.gz', 'wt', newline='') as stream:
        fields = ['family','cohort','type','method','setting','status',*ENDPOINTS,'hgt','wall','cpu','rss']
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for (family,t,m,s), obs in sorted(observations.items()):
            writer.writerow(dict(family=family, cohort=cases['empirical',family]['condition'], type=t,
                                 method=m, setting=s, **obs))
    save(out/'completion.csv',counts)
    save(out/'endpoints.csv',stats)
    save(out/'paired.csv',deltas)
    save(out/'resources.csv',resources)
    accuracy_plot(out,stats)
    runtime_plot(out,observations,[f for _,f in sorted(cases)])
    (out/'audit.json').write_text(json.dumps(dict(planned=len(jobs),recorded=len(observations),
        statuses=dict(Counter(r['status'] for r in observations.values())),protocol=json.loads(info['protocol']),
        qualification=json.loads(info['qualification'])),indent=2)+'\n')

if __name__=='__main__':
    main()
