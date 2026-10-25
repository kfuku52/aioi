"""Packaged independent benchmark oracles; never a native/runtime dependency.

The five functions are copied verbatim from the existing RF/JC and Fig.5 AA
validators. Provenance and AST-equivalence evidence are saved with delivery.
This closes the audit driver's dependency on untracked development helpers.
"""
import collections
from pathlib import Path

import dendropy
from dendropy.calculate import treecompare
import numpy as np
from scipy.linalg import expm
from scipy.special import gammainc, gammaincinv, logsumexp
from trees import parse

ORDER = 'ARNDCQEGHILKMFPSTWYV'

def site_logs(alignment,tree):
    sequences={};name=None
    for line in Path(alignment).read_text().splitlines():
        if line.startswith('>'):name=line[1:];sequences[name]=''
        elif line.strip():sequences[name]+=line.strip()
    labels=sorted(sequences);patterns=collections.Counter(zip(*(sequences[n] for n in labels)))
    states=np.array([['ACGT'.index(c) for c in p] for p in patterns]);positions={n:i for i,n in enumerate(labels)}
    nodes,root=parse(Path(tree).read_text());Q=np.full((4,4),1/3);np.fill_diagonal(Q,-1)
    def visit(i):
        n=nodes[i]
        if not n['children']:return np.eye(4)[states[:,positions[n['label']]]],np.zeros(len(patterns))
        partial=np.ones((len(patterns),4));scale=np.zeros(len(patterns))
        for c in n['children']:
            child,cs=visit(c);partial*=child@expm(Q*nodes[c]['length']).T;scale+=cs
        total=partial.sum(axis=1);assert np.all(total>0)
        return partial/total[:,None],scale+np.log(total)
    partial,scale=visit(root)
    return np.log(partial@np.full(4,.25))+scale,np.array(list(patterns.values()))

def rf(truth,tree,rooted=False):
    ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,preserve_underscores=True,
                                        rooting='force-rooted' if rooted else 'force-unrooted')
    a,b=[dendropy.Tree.get(path=str(v),**kw) for v in (truth,tree)]
    return treecompare.symmetric_difference(a,b)

def likelihood(tree, alignment, model):
    pi=np.array(model['frequencies']);q=np.zeros((20,20));index=0
    for i in range(20):
        for j in range(i+1,20):
            x=model['exchangeabilities'][index];index+=1
            q[i,j]=x*pi[j];q[j,i]=x*pi[i]
    q-=np.diag(q.sum(axis=1));q/= -pi@q.diagonal()
    nodes,root=parse(Path(tree).read_text());sites=len(next(iter(alignment.values())))
    ambiguities={c:{c} for c in ORDER};ambiguities.update(B=set('DN'),Z=set('EQ'),J=set('IL'),X=set(ORDER),**{'?':set(ORDER),'-':set(ORDER)})
    tips={name:np.array([[float(c in ambiguities[base]) for c in ORDER] for base in text]) for name,text in alignment.items()}
    logs=[]
    for rate,weight in zip(model['category_rates'],model['category_weights']):
        if weight==0:continue
        def visit(i):
            node=nodes[i]
            if not node['children']:return tips[node['label']],np.zeros(sites)
            values=np.ones((sites,20));offset=np.zeros(sites)
            for child in node['children']:
                partial,scale=visit(child)
                # Pade matrix exponential is independent of native Jacobi spectral decomposition.
                p=expm(q*nodes[child]['length']*rate)
                assert p.min()>-1e-13
                values*=partial@np.maximum(p,0).T;offset+=scale
            maximum=values.max(axis=1);safe=np.where(maximum>0,maximum,1)
            with np.errstate(divide='ignore'):offset+=np.log(maximum)
            return values/safe[:,None],offset
        values,offset=visit(root)
        with np.errstate(divide='ignore'):logs.append(np.log(values@pi)+offset+np.log(weight))
    return float(logsumexp(np.array(logs),axis=0).sum())

def gamma_error(model):
    a=model['gamma_shape'];p=model['invariant_fraction']
    bins=np.r_[0.,gammaincinv(a,[.25,.5,.75]),np.inf]
    rates=np.r_[0.,4*np.diff(gammainc(a+1,bins))/(1-p)]
    weights=np.r_[p,np.full(4,(1-p)/4)]
    return max(float(np.max(abs(rates-model['category_rates']))),float(np.max(abs(weights-model['category_weights']))))

def fasta(path):
    sequences = {}; name = None
    for line in Path(path).read_text().splitlines():
        if line.startswith('>'):
            name = line[1:].strip(); assert name not in sequences
            sequences[name] = ''
        else:
            assert name is not None
            sequences[name] += ''.join(line.split()).upper()
    assert len(sequences)>=4 and len({len(s) for s in sequences.values()})==1
    assert all(set(s)<=set('ARNDCQEGHILKMFPSTWYVBZJX?-') for s in sequences.values())
    return sequences
