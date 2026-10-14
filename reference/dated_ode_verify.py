#!/usr/bin/env python3
"""Development-only independent simultaneous-clade DOP853 dated oracle.

E and all ordinary gene clades are integrated together, plus origin quadrature.
No native raw B, fixed mesh, Hermite interpolation, or X inverse recurrence is
used. Full latent H enumeration is only the observed-topology sum; unobserved
continuous histories remain integrated through the branching ODE.
"""
import argparse
import itertools
import json
import math
from pathlib import Path
import subprocess
import numpy as np
from scipy.integrate import solve_ivp

SPECIES = [('A', (), 0), ('B', (), 0), ('C', (), 0), ('AB', (0, 1), .5), ('R', (3, 2), 1)]
MAPPING = {'a': 0, 'b': 1, 'c': 2, 'd': 0}

def clades(tree):
    if isinstance(tree, str):
        return [tree]
    return clades(tree[0]) + clades(tree[1]) + [tree]

def newick(t, lengths=False):
    text = t if isinstance(t,str) else '('+','.join(newick(x,lengths) for x in t)+')'
    return text+(':0.1' if lengths else '')

def oracle(tree, rates, rho, stem, origin):
    nodes = clades(tree)
    n = 5
    parents = [3,3,4,4,None]
    indexes = {node:j for j,node in enumerate(nodes)}
    size = (1+len(nodes))*n
    y = np.zeros(size+1+len(nodes))
    volume = 0
    crown = None
    times = sorted(set([0,.5,1,1+stem]))
    for lo,hi in zip(times,times[1:]):
        z = y[:size].reshape(-1,n)
        for e,(_,children,age) in enumerate(SPECIES):
            if age != lo:
                continue
            z[0,e] = (1-rho[e]) if not children else z[0,children[0]]*z[0,children[1]]
            for j,node in enumerate(nodes):
                if not children:
                    z[j+1,e] = rho[e] if isinstance(node,str) and MAPPING[node]==e else 0
                else:
                    a,b = children
                    z[j+1,e] = z[j+1,a]*z[0,b]+z[0,a]*z[j+1,b]
                    if not isinstance(node,str):
                        u,v=indexes[node[0]]+1,indexes[node[1]]+1
                        z[j+1,e] += z[u,a]*z[v,b]+z[v,a]*z[u,b]
        if lo == 1:
            crown = z[:,4].copy()
        active = [e for e,(_,_,age) in enumerate(SPECIES) if age<=lo and (SPECIES[parents[e]][2] if parents[e] is not None else 1+stem)>lo]
        volume += (hi-lo)*len(active)
        lam,tau,mu = rates
        if len(active)<2:
            tau=0
        def rhs(t,y):
            f=y[:size].reshape(-1,n)
            dy=np.zeros_like(y)
            d=dy[:size].reshape(-1,n)
            for e in active:
                recipients=[a for a in active if a!=e]
                mean=f[:,recipients].mean(axis=1) if recipients else np.zeros(len(nodes)+1)
                d[0,e]=mu-(lam+mu+tau)*f[0,e]+lam*f[0,e]**2+tau*f[0,e]*mean[0]
                for j,node in enumerate(nodes):
                    u=j+1
                    d[u,e]=-(lam+mu+tau)*f[u,e]+2*lam*f[0,e]*f[u,e]+tau*(f[u,e]*mean[0]+f[0,e]*mean[u])
                    if not isinstance(node,str):
                        a,b=indexes[node[0]]+1,indexes[node[1]]+1
                        d[u,e]+=2*lam*f[a,e]*f[b,e]+tau*(f[a,e]*mean[b]+f[b,e]*mean[a])
            dy[size:]=f[:,active].sum(axis=1)
            return dy
        sol=solve_ivp(rhs,(lo,hi),y,method='DOP853',rtol=2e-12,atol=2e-14)
        assert sol.success,sol.message
        y=sol.y[:,-1]
    if stem==0:
        f=y[:size].reshape(-1,n)
        f[:,4]=f[:,3]*f[0,2]+f[:,2]*f[0,3]
        f[0,4]=f[0,3]*f[0,2]
        for j,node in enumerate(nodes):
            if not isinstance(node,str):
                a,b=indexes[node[0]]+1,indexes[node[1]]+1
                f[j+1,4]+=f[a,3]*f[b,2]+f[b,3]*f[a,2]
        crown=f[:,4].copy()
    out=crown if origin=='crown' else y[size:]/volume
    factorial=math.prod(math.factorial(sum(MAPPING[x]==sp for x in nodes if isinstance(x,str))) for sp in range(3))
    return out[-1]/factorial, 1-out[0]

def canonical(t):
    if isinstance(t,str):return t
    children=[canonical(t[0]),canonical(t[1])]
    return tuple(sorted(children,key=newick))

def shapes(labels):
    if len(labels)==1:return [labels[0]]
    result=[]
    for n in range(1,len(labels)):
        for left in itertools.combinations(labels,n):
            if labels[0] not in left:continue
            right=tuple(x for x in labels if x not in left)
            result.extend(canonical((a,b)) for a in shapes(left) for b in shapes(right))
    return result

def forward(h,eta):
    if isinstance(h,str):return {h:1.}
    result={}
    m=sum(not isinstance(x,str) for x in h)
    def add(t,w):
        t=canonical(t);result[t]=result.get(t,0)+w
    for a,pa in forward(h[0],eta).items():
        for b,pb in forward(h[1],eta).items():add((a,b),(1-eta if m else 1)*pa*pb)
    if m:
        for side in (0,1):
            child,other=h[side],h[1-side]
            if isinstance(child,str):continue
            for a,pa in forward(child[0],eta).items():
                for b,pb in forward(child[1],eta).items():
                    for c,pc in forward(other,eta).items():
                        add(((a,c),b),eta/(2*m)*pa*pb*pc)
                        add(((b,c),a),eta/(2*m)*pa*pb*pc)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    records=[]
    cases=[('a','b'),(('a','b'),'c'),(('a','c'),'b'),(('a','c'),('b','d'))]
    for model,rates in [('DL',(.3,0,.2)),('DTL',(.3,.2,.4)),('DTLX',(.3,.2,.4))]:
        for rho,stem,origin in itertools.product([.4,1],[0,.7],['crown','uniform']):
            d=a.output/f'{model}-{rho}-{stem}-{origin}';d.mkdir(exist_ok=True)
            (d/'species.nwk').write_text('((A:0.5,B:0.5)AB:0.5,C:1)R;')
            (d/'quality.tsv').write_text('species\tdetection_prob\n'+''.join(f'{x}\t{rho}\n' for x in 'ABC'))
            (d/'rates.json').write_text(json.dumps(dict(zip(['duplication','transfer','loss'],rates))))
            latent_cache={}
            for i,tree in enumerate(cases):
                leaves=[x for x in clades(tree) if isinstance(x,str)]
                (d/'gene.nwk').write_text(newick(tree,True)+';')
                (d/'alignment.fa').write_text(''.join(f'>{x}\nACGT\n' for x in leaves))
                (d/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{x}\t{"ABC"[MAPPING[x]]}\n' for x in leaves))
                args=[str(a.executable.resolve()),'evaluate','--species-tree',str(d/'species.nwk'),'--gene-tree',str(d/'gene.nwk'),'--alignment',str(d/'alignment.fa'),'--mapping',str(d/'mapping.tsv'),'--species-quality',str(d/'quality.tsv'),'--dtl-parameters',str(d/'rates.json'),'--datatype','dna','--model','JC','--species-units','time','--parameter-mode','fixed','--reconciliation',model,'--stem-length',str(stem),'--origin',origin]
                if model=='DTLX':args.extend(['--x-rate','fixed:0.3'])
                completed=subprocess.run(args,capture_output=True,text=True);assert completed.returncode in (0,4),(completed.returncode,completed.stderr)
                native=json.loads(completed.stdout)
                prob,z=oracle(tree,rates,[rho]*3+[0,0],stem,origin)
                if model=='DTLX':
                    labels=tuple(sorted(leaves))
                    if labels not in latent_cache:
                        latent_cache[labels]=[(h,oracle(h,rates,[rho]*3+[0,0],stem,origin)[0],forward(h,.3)) for h in shapes(labels)]
                    prob=sum(raw*dist.get(canonical(tree),0) for h,raw,dist in latent_cache[labels])
                expected=math.log(prob/z) if prob>0 else None;actual=native['scores']['log_reconciliation']
                if expected is None:
                    assert actual is None and completed.returncode==4 and not native['scores']['feasible']
                    error=0
                else:
                    assert actual is not None,(expected,completed.stderr,args)
                    error=abs(expected-actual);assert error<1e-8,(expected,actual,error,args)
                assert abs(z-native['solver']['ascertainment_probability'])<1e-9
                records.append(dict(model=model,rho=rho,stem=stem,origin=origin,tree=newick(tree),log_error=error,expected=expected,actual=actual))
    summary=dict(status='passed',cases=len(records),max_log_error=max(x['log_error'] for x in records),oracle='simultaneous_clades_DOP853_rtol2e-12_atol2e-14_origin_augmented_ODE',records=records)
    (a.output/'verification.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k!='records'}))
if __name__=='__main__':main()
