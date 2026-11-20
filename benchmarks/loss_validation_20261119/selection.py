"""Paired gene-family ascertainment experiment with independent Monte Carlo normalisers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import random
from pathlib import Path
import numpy as np
from scipy.special import logsumexp, xlogy

from histories import OUT, run
from rf_power_generate import te, remove_planted_root, export, forward, forward_x1, newick

GRID=np.arange(25)*.05
MIXTURE=np.array([.15,.35,.65,.95])
RATE=dict(duplication=.25,transfer=.12,loss=.35)


def prepare(index):
    seed=2526111900+index*100
    np.random.seed(seed);random.seed(seed)
    s=export(remove_planted_root(te.species_tree_n_age(16,1.,model='yule'),inplace=False),species=True).strip()
    paired=[]
    for arm in range(2):
        rng=np.random.default_rng(seed+1+arm)
        for attempt in range(1,10001):
            h,events,mapping,_=forward(s,RATE,rng)
            if h is None:continue
            if arm and not (12<=len(mapping)<=24 and len(set(mapping.values()))>=8):continue
            g=forward_x1(h,.25,rng,[])
            paired.append(dict(species=s,gene=newick(g),mapping=mapping,simulate=bool(arm),
                               seed=710000000+index*100,attempt=attempt))
            break
        else:raise RuntimeError('admission attempts exhausted')
    return dict(index=index,seed=seed,cases=paired)


def probability(hist, mixture=MIXTURE, trials=65536):
    losses,root,other,nonempty,eligible=np.array(hist,dtype=float).T
    def logdensity(grid):
        l=grid[:,None]
        return xlogy(losses,l)-root*np.log(1+.25+l)-other*np.log(1+.25+.12+l)
    w=np.exp(logdensity(GRID)-logsumexp(logdensity(mixture),axis=0)+np.log(len(mixture)))
    a=w@eligible
    return dict(eligible=a/trials,nonempty=(w@nonempty)/trials,
                ess=np.divide(a*a,(w*w)@eligible,out=np.zeros_like(a),where=(w*w)@eligible>0))


def experiment(probe,item):
    result=dict(index=item['index'],seed=item['seed'],inputs=item['cases'])
    try:
        fits=[run(probe,c) for c in item['cases']]
        for f in fits:
            if 'error' in f:raise RuntimeError(f['error'])
        audit=item['cases'][1].get('audit',False)
        hist=[probability(h,np.array([0,.15,.35,.65,.95,1.2]),196608) if audit else probability(h)
              for h in fits[1]['hist']]
        grids=[[r or {'ll':None,'z':None} for r in f['grid']] for f in fits]
        ll=np.array([[r['ll'] if r['ll'] is not None else -np.inf for r in grid] for grid in grids])
        z=np.array([r['z'] or np.nan for r in grids[0]])
        assert np.allclose(z,[r['z'] or np.nan for r in grids[1]],equal_nan=True)
        ordinary=ll-np.log(z)
        adm=np.array([h['eligible'] for h in hist])
        finite=np.isfinite(ll[1]) & np.isfinite(z)
        assert np.all(adm[:,finite]>0) and np.isfinite(ordinary).any(axis=1).all()
        def pick(a):
            a=np.where(np.isfinite(a),a,-np.inf)
            if not np.isfinite(a).any():raise ValueError('no finite loss parameter')
            return int(np.argmax(a))
        i0,i1=map(pick,ordinary)
        idx=pick(ll[1]-np.log(adm.mean(axis=0)))
        rep=[pick(ll[1]-np.log(x)) for x in adm]
        def encode(a):return [float(v) if np.isfinite(v) else None for v in a]
        result.update(status='success',nonempty=GRID[i0],filtered=GRID[i1],corrected=GRID[idx],
            replicate_fits=GRID[rep].tolist(),effective_sample_sizes=[float(h['ess'][idx]) for h in hist],
            z_nonempty=encode(z), z_mc_nonempty=[encode(h['nonempty']) for h in hist],
            z_mc_filter=adm.tolist(),ll_nonempty=encode(ll[0]),ll_filtered=encode(ll[1]),
            n_admissible_grid=int(finite.sum()))
    except Exception as e:result.update(status='failed',error=repr(e))
    return result


def main(probe,audit=False):
    OUT.mkdir(exist_ok=True,parents=True)
    if audit:
        with gzip.open(OUT/'selection.jsonl.gz','rt') as f:
            cases=[dict(index=r['index'],seed=r['seed'],cases=r['inputs']) for r in map(json.loads,f)]
        for item in cases:
            item['cases'][1]['audit']=True
            item['cases'][1]['seed']+=33739871
    else:
        cases=[prepare(j) for j in range(128)]
    with ThreadPoolExecutor(4) as pool:
        res=list(pool.map(lambda item:experiment(probe,item),cases))
    with gzip.open(OUT/('selection-audit.jsonl.gz' if audit else 'selection.jsonl.gz'),'wt') as out:
        for r in res:out.write(json.dumps(r,separators=(',',':'),allow_nan=False)+'\n')
    print('selection',Counter(r['status'] for r in res))
    bad=[r['error'] for r in res if r['status']!='success']
    if bad:raise RuntimeError(str(Counter(bad).most_common(4)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('probe');parser.add_argument('--audit',action='store_true')
    args=parser.parse_args();main(args.probe,args.audit)

