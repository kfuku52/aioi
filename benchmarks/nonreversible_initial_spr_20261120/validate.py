"""Quartet topology positive control and independent, direct per-site pruning at the NJ start."""
import argparse
import gzip
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import numpy as np
from scipy.linalg import expm
from scipy.special import logsumexp
from paired import PREV, inputs, public_fit, joint, parse, summary, sha

AMPS=[0.,-.4,.4,-.8,.8]
RATES=dict(duplication=.1,transfer=.1,loss=.2,eta=.1)


def direct(newick,sequences):
    nodes,root=parse(newick)
    adj=[{} for n in nodes]
    for i,n in enumerate(nodes):
        for c in n['children']: adj[i][c]=adj[c][i]=nodes[c]['length']
    a,b=nodes[root]['children']
    adj[a][b]=adj[b][a]=adj[a].pop(root)+adj[b].pop(root)
    adj[root].clear()
    leaves={i:n['label'] for i,n in enumerate(nodes) if not n['children']}
    matrices=[]
    for amplitude in AMPS:
        q=np.full((4,4),1/3);np.fill_diagonal(q,-1.)
        for i in range(4):
            q[i,(i+1)%4]+=amplitude/3;q[i,(i+3)%4]-=amplitude/3
        matrices.append(q)
    out={}
    for i,nb in enumerate(adj):
        for j,length in nb.items():
            if i>=j: continue
            desc=set()
            def collect(i,parent):
                if i in leaves:desc.add(leaves[i])
                for child in adj[i]:
                    if child!=parent:collect(child,i)
            collect(i,j)
            split=min(tuple(sorted(desc)),tuple(sorted(set(sequences)-desc)))
            scores=[]
            for q in matrices:
                def cond(k,parent):
                    if k in leaves: return np.eye(4)[sequences[leaves[k]]].T
                    x=1.
                    for child,dist in adj[k].items():
                        if child!=parent:x=x*(expm(q*dist)@cond(child,k))
                    return x
                half=expm(q*length/2)
                p=.25*((half@cond(i,j))*(half@cond(j,i))).sum(axis=0)
                scores.append(np.log(p).sum())
            out[split]=[scores[0],logsumexp(scores)-np.log(len(scores))]
    return out


def check(binary,search,d):
    rng=random.Random(168381)
    # The input split is ab|cd; the constructed alignment supports ac|bd.
    l=np.array(rng.choices(range(4),k=420));r=np.array(rng.choices(range(4),k=420))
    seq={k:np.array([rng.randrange(4) if rng.random()<.045 else v for v in anc]) for k,anc in zip('abcd',[l,r,l,r])}
    start='((a:.11,b:.08):.11,(c:.12,d:.09):.09);'
    (d/'initial').write_text(start)
    (d/'alignment').write_text(''.join('>'+k+'\n'+''.join('ACGT'[i] for i in s)+'\n' for k,s in seq.items()))
    (d/'species').write_text('((a:1,c:1):1,(b:1,d:1):1);')
    (d/'mapping').write_text('gene\tspecies\n'+''.join(f'{k}\t{k}\n' for k in seq))
    paths={k:str(d/k) for k in ('alignment','species','mapping','initial')}
    initial,_=public_fit(binary,paths,d,start,RATES,'roots')
    exact=direct(start,seq)
    assert len(exact)==5
    target=summary(parse('((a,c),(b,d));'))[2]
    result={}
    for arm in ['V','N']:
        nums,tree=subprocess.check_output([search,*[paths[k] for k in ('initial','alignment','species','mapping')],arm],text=True).splitlines()
        first,final,s,r,dr,tr,lr,eta,rounds,moves,*_=map(float,nums.split())
        rooted=initial['root_support']['roots']
        wanted=max(exact[summary(parse(e['gene_tree_newick']))[3]][int(arm=='N')]+e['log_reconciliation'] for e in rooted)
        err_sites=max(abs(exact[summary(parse(e['gene_tree_newick']))[3]][1]-e['log_sequence_circulation']) for e in rooted)
        assert abs(first-wanted)<1e-7 and err_sites<1e-7
        assert summary(parse(tree))[2]==target and moves>=1 and first<final
        st=dict(duplication=dr,transfer=tr,loss=lr,eta=eta)
        doc,_=public_fit(binary,paths,d,tree,st,'roots')
        assert abs(joint(doc,arm,4)-final)<1e-7
        result[arm]=dict(initial_abs_error=abs(first-wanted),all_root_max_abs_error=err_sites,
                         final_abs_error=abs(joint(doc,arm,4)-final),moves=int(moves),sweeps=int(rounds))
    return result


def panel(binary,d):
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f:
        cases=list(map(json.loads,f))
    results={}
    for case in cases:
        cond=case['condition']
        if cond in results:continue
        paths=inputs(d,case)
        lines=case['fasta'].splitlines()
        seq={k[1:]:np.array(['ACGT'.index(x) for x in v]) for k,v in zip(lines[::2],lines[1::2])}
        exact=direct(case['initial'],seq)
        doc,_=public_fit(binary,paths,d,case['initial'],RATES,'roots')
        roots=doc['root_support']['roots']
        assert len(exact)==len(roots)==2*len(seq)-3
        error=max(abs(exact[summary(parse(r['gene_tree_newick']))[3]][1]-r['log_sequence_circulation']) for r in roots)
        rev_error=max(abs(ll[0]-doc['scores']['log_sequence']) for ll in exact.values())
        assert max(error,rev_error)<1e-7
        results[cond]=dict(family=case['family'],roots=len(roots),max_abs_error=error,reversible_error=rev_error)
        if len(results)==4:break
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('search',type=Path)
    p.add_argument('output',type=Path);p.add_argument('--panel',action='store_true');args=p.parse_args()
    with TemporaryDirectory() as tmp:
        result=panel(args.binary,Path(tmp)) if args.panel else check(args.binary,args.search,Path(tmp))
    print(result)
    args.output.write_text(json.dumps(dict(checks=result,binary=sha(args.binary),search=sha(args.search)),indent=2)+'\n')
