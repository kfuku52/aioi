"""Simulate 120 family-specific unrestricted stationary DNA processes on new histories."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.linalg import expm

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/unrest-root-20261120'
OLD=ROOT/'docs/validation/replacement-cycles-20261120/cycles.jsonl.gz'
sys.path.insert(0,str(HERE.parent/'manuscript_confirmation_20261119'))
from prepare import standard, nested, nj_start


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def records(p):
    with gzip.open(p,'rt') as stream:
        return list(map(json.loads,stream))


def stationary(q):
    a=q.T.copy()
    a[-1]=1
    pi=np.linalg.solve(a,[0.,0.,0.,1.])
    assert min(pi)>0 and np.allclose(pi@q,0)
    return pi


def generate():
    design=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    design['seeds']['master']=1423000000
    for g in range(2):
        for r in range(6):
            for i in range(10):
                c=standard(design,g,r,i)
                seed=c['seed']+481373
                rng=np.random.default_rng(seed)
                q=np.zeros((4,4))
                q[~np.eye(4,dtype=bool)]=np.exp(rng.normal(0,.8,12))
                q-=np.diag(q.sum(axis=1))
                pi=stationary(q)
                q/=-pi@q.diagonal()
                sequences={}
                def descend(node,states):
                    if not node['children']:
                        sequences[node['label']]=''.join(np.array(list('ACGT'))[states])
                    for child in node['children']:
                        trans=expm(q*child['length'])
                        assert np.allclose(trans.sum(axis=1),1)
                        new=(rng.random(len(states))[:,None]>np.cumsum(trans,axis=1)[states,:3]).sum(axis=1)
                        descend(child,new)
                descend(nested(c['true_tree']),rng.choice(4,1000,p=pi))
                yield dict(family='unrest-'+c['family'],condition='general_UNREST',generator=c['generator'],
                           regime=c['regime'],seed=seed,history_seed=c['seed'],true_Q=q.tolist(),true_pi=pi.tolist(),
                           truth_root=c['true_tree'],species=c['species'],mapping=c['mapping'],
                           fasta=''.join(f'>{k}\n{s}\n' for k,s in sorted(sequences.items())),
                           initial=nj_start(sequences,seed+1001))


if __name__=='__main__':
    assert sha(OLD)=='24d2311dfc224d8343406ef8b885dd7e0b52b07e654f84d93fdbbefec88436c6'
    old=records(OLD)
    data=list(generate())
    assert len(old)==540 and len(data)==120
    for k in ('species','family','seed','fasta'):
        assert len({r[k] for r in old+data})==660,k
    assert not {r['history_seed'] for r in data}&{r['seed']-370101 for r in old}
    path=OUT/'general.jsonl.gz'
    with gzip.open(path,'xt') as f:
        for row in data:f.write(json.dumps(row,separators=(',',':'))+'\n')
    (OUT/'input-receipt.json').write_text(json.dumps(dict(old=sha(OLD),new=sha(path),
        design=sha(HERE/'design.md'),generator=sha(Path(__file__)),n=[540,120]),indent=2)+'\n')
