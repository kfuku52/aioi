"""Independent CTMC simulations and estimation of the shared reversible trees."""
import os
for variable in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[variable]='1'
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import time

import numpy as np
from scipy.linalg import expm

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/rate-mixture-roots-20261121'
sys.path[:0]=[str(HERE.parent/'manuscript_confirmation_20261119'),str(ROOT/'reference')]
from prepare import standard,nested,nj_start
from verify_native_models import DNA,AA,CODONS,CODE,codon_q,generator
from fair_compare import execute
from trees import summary,parse

TYPES=('dna','aa','codon')
MODELS=dict(dna='JC+R4',aa='LG+R4',codon='GY94+F3X4+R4')
ROOT_MODELS=dict(dna='circulation',aa='nq.pfam',codon='synonymous-cycle')
RATES=[.15,.55,1.15,2.15]
WEIGHTS=[.25]*4
RATE_NAMES=('duplication','transfer','loss')
def csv(v):return ','.join(format(x,'.17g') for x in v)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def records(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def save(path,rows):
    if path.exists():raise FileExistsError(path)
    with gzip.open(path.with_suffix('.pending'),'xt') as f:
        for row in rows:f.write(json.dumps(row,separators=(',',':'))+'\n')
    path.with_suffix('.pending').rename(path)

def circular(q,pi,groups,amplitude):
    flux=pi[:,None]*q
    for group in groups:
        pairs=list(zip(group,group[1:]+group[:1]))
        delta=amplitude*min(flux[i,j] for i,j in pairs)
        for i,j in pairs:flux[i,j]+=delta;flux[j,i]-=delta
    return flux/pi[:,None]

def settings(dt,positive,sign):
    if dt=='aa':
        raw=(ROOT/'include/aioi/detail/nq_pfam.hpp').read_text().split('nq_pfam{')[1].split('};')[0]
        q,pi=generator(np.fromstring(raw.rstrip().rstrip(','),sep=',').reshape(20,20))
        flux=pi[:,None]*q
        if not positive:q=(flux+flux.T)/(2*pi[:,None])
        return list(AA),q,pi,400
    if dt=='dna':
        alphabet=list(DNA);pi=np.full(4,.25);q=(np.ones((4,4))-4*np.eye(4))/3;groups=[[0,1,2,3]];n=1000
    else:
        alphabet=CODONS;comp=[.30,.20,.24,.26]*3
        q,pi=codon_q('GY94',comp,2.,.6)
        groups=[[CODONS.index(pre+b) for b in DNA] for pre in sorted({c[:2] for c in CODONS})
                if len({CODE[pre+b] for b in DNA})==1 and CODE[pre+'A']!='*']
        assert len(groups)==8
        n=300
    if positive:q=circular(q,pi,groups,sign*.8)
    return alphabet,q,pi,n

def simulate(c,dt,rep):
    # Non-overlapping simulation streams on the common family history.
    rng=np.random.default_rng(np.random.SeedSequence([c['seed'],TYPES.index(dt),721039]))
    pos=rep%2==0
    alphabet,q,pi,n=settings(dt,pos,(-1)**(rep//2))
    assert np.max(np.abs(pi@q))<1e-12 and np.max(np.abs(q.sum(1)))<1e-12
    alphabet=np.array(alphabet)
    cats=rng.choice(4,n,p=WEIGHTS)
    start=rng.choice(len(pi),n,p=pi)
    sequences={}
    def visit(node,ancestral):
        if not node['children']:
            sequences[node['label']]=alphabet[ancestral].tolist()
        for child in node['children']:
            states=np.empty_like(ancestral)
            for k,rate in enumerate(RATES):
                mask=cats==k
                transition=expm(q*(child['length']*rate))
                assert np.min(transition)>-1e-12 and np.max(abs(transition.sum(1)-1))<1e-11
                states[mask]=(rng.random(mask.sum())[:,None]>np.cumsum(transition,axis=1)[ancestral[mask],:-1]).sum(1)
            visit(child,states)
    visit(nested(c['true_tree']),start)
    return dict(family=c['family'],seed=c['seed'],generator=c['generator'],regime=c['regime'],type=dt,
                condition='directional' if pos else 'reversible',true_tree=c['true_tree'],truth=c['truth']['T2'],
                species=c['species'],mapping=c['mapping'],initial=nj_start(sequences,c['seed']+8201),
                fasta=''.join(f">{k}\n{''.join(v)}\n" for k,v in sorted(sequences.items())))

def generate(master,only=None):
    cfg=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    cfg['seeds']['master']=master
    for g in range(2):
        for r in range(6):
            for i in range(10):
                c=standard(cfg,g,r,i)
                for dt in ((only,) if only else TYPES):yield simulate(c,dt,i)

def inputs(d,c):
    for file,key in [('fa','fasta'),('species','species'),('tree','initial')]:
        (d/file).write_text(c[key])
    (d/'map').write_text('gene\tspecies\n'+''.join(f'{k}\t{v}\n' for k,v in sorted(c['mapping'].items())))
    (d/'rates').write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
    return ['--species-tree',d/'species','--gene-tree',d/'tree','--mapping',d/'map','--alignment',d/'fa',
            '--datatype',c['type'],'--model',MODELS[c['type']],'--reconciliation','DTLX','--dtl-parameters',d/'rates']

def invoke(binary,args,d,label):
    folder=d/label
    p=execute(list(map(str,[binary,*args])),folder,time.perf_counter()+180)
    cost=dict(wall=p['wall_seconds'],cpu=p.get('cpu_seconds'),rss=p['process_peak_rss_bytes'])
    if p['status'] in ('success','partial'):
        return p['status'],json.loads((folder/'stdout.log').read_text()),cost
    return p['status'],(folder/'stderr.log').read_text()[:600],cost

def fit(task):
    binary,c=task
    r={k:c[k] for k in ('family','type','condition')}
    r['costs']={}
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        common=inputs(d,c)
        fixed=['--free-rate-rates',csv(RATES),'--free-rate-weights',csv(WEIGHTS)]
        quiet=['--root-support','off','--event-support','off','--support-draws','0','--traceback-mode','off']
        for label,args in [('search',['infer','--parameter-mode','fixed','--x-rate','fixed:.2','--topology-moves','nni',
                                    '--max-evaluations','500000',*fixed]),
                           ('fit',['evaluate','--parameter-mode','ml','--x-rate','auto'])]:
            status,doc,cost=invoke(binary,[*args,*common,*quiet],d,label)
            r['costs'][label]=cost
            if status!='success':
                r.update(status=status,stage=label,detail=doc if isinstance(doc,str) else doc['search']['stop_reason'])
                return r
            if label=='search':
                tree=doc['reconciliation_state']['gene_tree']
                (d/'tree').write_text(tree)
            else:
                s=doc['reconciliation_state'];m=doc['model']
                assert summary(parse(s['gene_tree']))==summary(parse(tree))
                r.update(status='success',tree=s['gene_tree'],dtl={k:s[k] for k in RATE_NAMES},eta=s['eta'],
                         rates=m['category_rates'],weights=m['category_weights'],codon=m.get('codon_composition'),
                         omega=m.get('omega'),kappa=m['kappa'],ll=doc['scores']['log_sequence'])
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('directory',type=Path)
    p.add_argument('--master',type=int,default=1542000000);p.add_argument('--only',choices=TYPES)
    a=p.parse_args();a.directory.mkdir(parents=True,exist_ok=True)
    inp=a.directory/'inputs.jsonl.gz'
    if (a.directory/'fits.jsonl.gz').exists():raise FileExistsError('Use a fresh output directory for a new study')
    if inp.exists():
        rows=records(inp)
        expected=generate(a.master,a.only)
        # A resumed setup must use byte-equivalent observations and truth.
        from itertools import zip_longest
        if any(x!=y for x,y in zip_longest(rows,expected)):
            raise ValueError('Archived panel differs from requested generator, seed or alphabet')
    else:
        save(inp,generate(a.master,a.only))
        rows=records(inp)
    assert len({c['seed'] for c in rows})==120
    random.Random(32889).shuffle(rows)
    stats=Counter()
    def completed(result):
        for i,r in enumerate(result,1):
            stats[r['status']]+=1
            if i%20==0:print(i,dict(stats),flush=True)
            yield r
    path=a.directory/'fits.jsonl.gz'
    with ThreadPoolExecutor(4) as pool:save(path,completed(pool.map(fit,((a.binary,c) for c in rows))))
    (a.directory/'fits.json').write_text(json.dumps(dict(statuses=stats,binary=sha(a.binary),input=sha(inp),
            fits=sha(path),master=a.master,script=sha(__file__)),indent=2)+'\n')

if __name__=='__main__':main()
