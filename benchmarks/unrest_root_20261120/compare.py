"""Profile IQ-TREE UNREST at every identical midpoint; compare released cycle scores."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback

import numpy as np
from scipy.linalg import expm
from panel import HERE,ROOT,OUT,OLD,records,sha,stationary
from trees import parse,leaf_sets,canonical_split,summary


def clade_lengths(tree):
    nodes,root=parse(tree)
    _,clades=leaf_sets((nodes,root))
    return {tuple(sorted(clades[i])):n['length'] for i,n in enumerate(nodes) if i!=root}


def midpoint_roots(tree):
    nodes,r=parse(tree)
    adj=[{} for _ in nodes]
    for i,n in enumerate(nodes):
        for j in n['children']:
            if i!=r:adj[i][j]=adj[j][i]=nodes[j]['length']
    a,b=nodes[r]['children']
    adj[a][b]=adj[b][a]=nodes[a]['length']+nodes[b]['length']
    def child(u,prev):
        if not nodes[u]['children']:return nodes[u]['label']
        return '('+','.join(child(v,u)+':'+format(t,'.17g') for v,t in adj[u].items() if v!=prev)+')'
    out={}
    for u,others in enumerate(adj):
        for v,length in others.items():
            if u>=v:continue
            half=':'+format(length/2,'.17g')
            nw='('+child(u,v)+half+','+child(v,u)+half+');'
            out[summary(parse(nw))[3]]=nw
    assert len(out)==2*sum(len(n['children'])==0 for n in nodes)-3
    return out


def direct_ll(tree,seq,rates):
    q=np.zeros((4,4))
    q[~np.eye(4,dtype=bool)]=rates
    q-=np.diag(q.sum(axis=1))
    pi=stationary(q)
    q/=-pi@q.diagonal()
    nodes,r=parse(tree)
    alphabet={c:i for i,c in enumerate('ACGT')}
    def visit(u):
        n=nodes[u]
        if not n['children']:
            return np.eye(4)[[alphabet[x] for x in seq[n['label']]]].T
        out=1.
        for c in n['children']:
            out=out*(expm(q*nodes[c]['length'])@visit(c))
        return out
    return np.log(pi@visit(r)).sum(),pi


ENV={**os.environ,'OMP_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}


def invoke(cmd,d,limit=180.):
    if limit<=0:raise TimeoutError('family budget exhausted')
    with (d/'out').open('wb') as stdout,(d/'err').open('wb') as stderr:
        start=time.monotonic()
        proc=subprocess.Popen(list(map(str,cmd)),stdout=stdout,stderr=stderr,env=ENV)
        expired=threading.Event()
        def stop():
            if proc.poll() is None:
                expired.set()
                proc.kill()
        timer=threading.Timer(limit,stop)
        timer.start()
        try:
            pid,status,usage=os.wait4(proc.pid,0)
            assert pid==proc.pid
            proc.returncode=os.waitstatus_to_exitcode(status)
        finally:timer.cancel()
    cost=dict(wall=time.monotonic()-start,cpu=usage.ru_utime+usage.ru_stime,rss=usage.ru_maxrss)
    if expired.is_set():raise TimeoutError('wall budget exceeded')
    if proc.returncode:raise RuntimeError(f'exit {proc.returncode}: '+(d/'err').read_text()[-800:]+(d/'out').read_text()[-450:])
    return cost


def costs(*parts):
    return {k:(max if k=='rss' else sum)(part[k] for part in parts) for k in ('wall','cpu','rss')}


def iqfit(d,exe,tree,model,seed,limit):
    (d/'cand').write_text(tree)
    cmd=[exe,'-s',d/'fa','-te',d/'cand','-m',model,'-blfix','-blmin','1e-12','-root','-keep-ident',
         '-nt','1','-seed',str(seed),'-me','1e-7','-pre',d/'iq','-redo']
    cost=invoke(cmd,d,limit)
    check=gzip.decompress((d/'iq.ckp.gz').read_bytes()).decode()
    report=(d/'iq.iqtree').read_text()
    assert 'Model of substitution: '+model.split('+')[0] in report
    assert re.search(r'Number of free parameters .*?: '+('11' if model=='UNREST' else '8')+r'\b',report)
    ll=float(re.search(r'CandidateSet:\s+0: ([-.\deE+]+)',check)[1])
    assert abs(ll-float(re.search(r'Log-likelihood of the tree: ([-.\deE+]+)',report)[1]))<.0001
    def vector(field):
        return [float(v) for v in re.search(r'^ '+field+r': (.*)$',check,re.M)[1].split(',')]
    if model=='UNREST':
        returned=clade_lengths((d/'iq.treefile').read_text())
        sent=clade_lengths(tree)
        assert returned.keys()==sent.keys() and max(abs(sent[k]-returned[k]) for k in sent)<2e-9,'root or length changed'
    return ll,vector('rates'),vector('state_freq'),cost


def aioi(d,exe,mode,pi=None,rates=None):
    cmd=[exe,'evaluate','--gene-tree',d/'nj','--species-tree',d/'species','--mapping',d/'mapping',
         '--alignment',d/'fa','--datatype','dna','--model','GTR' if pi else 'JC','--parameter-mode','fixed',
         '--dtl-parameters',d/'rates','--reconciliation','DTLX','--x-rate','fixed:.2','--origin','uniform',
         '--ascertainment','at-least-one','--root-evidence',mode,'--event-support','off','--support-draws','0',
         '--traceback-mode','off']
    if pi:
        fmt=lambda vals:','.join(format(x,'.17g') for x in vals)
        cmd+=['--frequencies',fmt(np.array(pi)/sum(pi)),'--exchangeabilities',fmt(rates)]
    cost=invoke(cmd,d)
    doc=json.loads((d/'out').read_text())
    assert doc['status']=='success'
    return doc,cost


def execute(item,args,check_cells):
    idx,c=item
    row={k:c[k] for k in ('family','condition','generator','regime')}
    row['cost']={}
    phase='prepare'
    try:
        with tempfile.TemporaryDirectory(prefix='aioi-unrest-') as tmp:
            d=Path(tmp)
            (d/'fa').write_text(c['fasta'])
            (d/'nj').write_text(c['initial'])
            (d/'species').write_text(c['species'])
            (d/'mapping').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(c['mapping'].items())))
            (d/'rates').write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
            roots=midpoint_roots(c['initial'])
            truth=summary(parse(c['truth_root']))[3]
            row['m']=len(roots)
            row['available']=truth in roots
            fitted={}
            measurements={}
            seed=117
            for phase in (('unrest','cycle') if idx%2 else ('cycle','unrest')):
                if phase=='cycle':
                    g,g_rates,pi,fit_cost=iqfit(d,args.iq,c['initial'],'GTR+FO',seed,180)
                    native,n_cost=aioi(d,args.aioi,'joint',pi,g_rates)
                    assert abs(g-native['scores']['log_sequence'])<1e-4,(g,native['scores'])
                    row['gtr_difference']=g-native['scores']['log_sequence']
                    measurements['cycle']=costs(fit_cost,n_cost)
                    for key,doc in [('cycle',native),('jc',aioi(d,args.aioi,'joint')[0])]:
                        assert doc['root_support']['circulation_cycles']==3
                        scores={}
                        for e in doc['root_support']['roots']:
                            split=summary(parse(e['gene_tree_newick']))[3]
                            scores[split]=(e['log_sequence_circulation'],e['log_reconciliation'])
                        assert scores.keys()==roots.keys()
                        fitted[key]=scores
                else:
                    llmap={}
                    timing=[]
                    budget=180.
                    for i,(key,nw) in enumerate(roots.items()):
                        ll,rates,pi,cost=iqfit(d,args.iq,nw,'UNREST',seed,budget)
                        timing.append(cost)
                        budget-=cost['wall']
                        if i==0 and c['family'] in check_cells:
                            lines=c['fasta'].splitlines()
                            seq=dict(zip((s[1:] for s in lines[::2]),lines[1::2],strict=True))
                            direct,stationary_pi=direct_ll(nw,seq,rates)
                            row['oracle_abs_error']=abs(direct-ll)
                            assert np.max(abs(np.array(pi)-stationary_pi))<1e-6 and abs(direct-ll)<.001,(direct,ll)
                        llmap[key]=ll
                    measurements['unrest_sequence']=costs(*timing)
                    rec,reccost=aioi(d,args.aioi,'reconciliation')
                    fitted['rec']={summary(parse(e['gene_tree_newick']))[3]:e['log_reconciliation'] for e in rec['root_support']['roots']}
                    measurements['unrest_joint']=costs(measurements['unrest_sequence'],reccost)
                    assert measurements['unrest_joint']['wall']<=180
                    fitted['unrest']=llmap
            assert measurements['cycle']['wall']<=180
            row['cost']=measurements
            row['edges']=[]
            for k in roots:
                cs,rec=fitted['cycle'][k]
                jc,rec2=fitted['jc'][k]
                assert rec==rec2==fitted['rec'][k]
                row['edges'].append(dict(split=list(k),truth=k==truth,unrest=fitted['unrest'][k],cycle=cs,jc=jc,rec=rec))
            row['status']='success'
    except Exception as e:
        row.update(status='timeout' if isinstance(e,TimeoutError) else 'failed',phase=phase,error=traceback.format_exc(limit=3))
    return row


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--iq',required=True,type=Path)
    p.add_argument('--aioi',required=True,type=Path)
    p.add_argument('--workers',type=int,default=7)
    p.add_argument('--smoke',action='store_true')
    args=p.parse_args()
    sealed=json.loads((OUT/'input-receipt.json').read_text())
    assert sealed['old']==sha(OLD) and sealed['new']==sha(OUT/'general.jsonl.gz') and sealed['design']==sha(HERE/'design.md')
    assert sha(args.aioi)==json.loads((ROOT/'docs/validation/three-cycle-default-20261120/checks.json').read_text())['release_sha256']
    cases=records(OLD)+records(OUT/'general.jsonl.gz')
    check_cells={}
    for c in cases:check_cells.setdefault((c['generator'],c['condition']),c['family'])
    checked=set(check_cells.values())
    if args.smoke:
        for i in (0,540):
            r=execute((i,cases[i]),args,checked)
            print({k:v for k,v in r.items() if k!='edges'},flush=True)
            assert r['status']=='success'
        return
    tasks=list(enumerate(cases));random.Random(119).shuffle(tasks)
    inventory=Counter()
    out=OUT/'root-profiles.jsonl.gz'
    with gzip.open(out.with_suffix('.pending'),'xt') as f,ThreadPoolExecutor(args.workers) as pool:
        for i,r in enumerate(pool.map(lambda item:execute(item,args,checked),tasks),1):
            inventory[r['status']]+=1
            f.write(json.dumps(r,separators=(',',':'),allow_nan=False)+'\n')
            if i%40==0:
                print(i,dict(inventory),flush=True)
    out.with_suffix('.pending').rename(out)
    (OUT/'root-run.json').write_text(json.dumps(dict(inventory=inventory,cores=args.workers,host=os.uname().machine,threads=1,
        iq_version=subprocess.check_output([args.iq,'--version'],text=True).splitlines()[0],design=sealed['design'],
        binaries={str(k):sha(k) for k in [args.aioi,args.iq]},driver=sha(Path(__file__)),results=sha(out)),indent=2)+'\n')
    assert inventory=={'success':660},inventory

if __name__=='__main__':
    main()
