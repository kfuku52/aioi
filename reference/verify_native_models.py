"""Independent scipy.expm pruning for native root profiles and 61-state likelihoods."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.linalg import expm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
from trees import parse, summary
from edge_speed_aa_verify import fasta

EX = ROOT / 'examples'
DNA = 'ACGT'
AA = 'ARNDCQEGHILKMFPSTWYV'
# NCBI standard code in T,C,A,G order, independent of the C++ A,C,G,T table.
CODE = dict(zip(map(''.join, product('TCAG', repeat=3)),
                'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'))
CODONS = sorted(c for c, aa in CODE.items() if aa != '*')


def masks(sequence, alphabet):
    pieces = [sequence[i:i+3] for i in range(0,len(sequence),3)] if alphabet==CODONS else list(sequence)
    def possible(symbol,state):
        if alphabet==CODONS:
            return all(a==b or a in 'N-?' for a,b in zip(symbol,state))
        if alphabet==AA:
            return symbol==state or symbol in 'X-?' or state in {'B':'DN','Z':'EQ','J':'IL'}.get(symbol,'')
        return symbol==state or symbol in 'N-?' or (symbol=='R' and state in 'AG')
    return np.array([[possible(c,s) for c in pieces] for s in alphabet],float)


def pruned(q, pi, data, alphabet, tree, rates=(1,), weights=(1,)):
    nodes,root=parse(tree)
    tips={k:masks(v,alphabet) for k,v in data.items()}
    total=0
    for rate,weight in zip(rates,weights):
        transitions={n['length']:expm(q*(n['length']*rate)) for n in nodes}
        def visit(i):
            if not nodes[i]['children']:return tips[nodes[i]['label']]
            a,b=nodes[i]['children']
            return (transitions[nodes[a]['length']]@visit(a))*(transitions[nodes[b]['length']]@visit(b))
        total+=weight*(pi@visit(root))
    return np.log(total).sum()


def midpoints(tree):
    nodes,r=parse(tree)
    adj=[{} for n in nodes]
    for i,n in enumerate(nodes):
        for j in n['children']:
            if i!=r:adj[i][j]=adj[j][i]=nodes[j]['length']
    a,b=nodes[r]['children']
    adj[a][b]=adj[b][a]=nodes[a]['length']+nodes[b]['length']
    def branch(u,parent):
        if not nodes[u]['children']:return nodes[u]['label']
        return '('+','.join(branch(v,u)+f':{t:.17g}' for v,t in adj[u].items() if v!=parent)+')'
    result={}
    for u,adjacent in enumerate(adj):
        for v,t in adjacent.items():
            if u>=v:continue
            root=f'({branch(u,v)}:{t/2:.17g},{branch(v,u)}:{t/2:.17g});'
            result[summary(parse(root))[3]]=root
    return result


def generator(q):
    np.fill_diagonal(q,0)
    q-=np.diag(q.sum(axis=1))
    a=q.T.copy()
    a[-1]=1
    pi=np.linalg.solve(a,np.r_[np.zeros(len(q)-1),1.])
    return q/(-pi@q.diagonal()),pi


def codon_q(base, comp, kappa, omega):
    def freq(c):
        if len(comp)==61:return comp[CODONS.index(c)]
        return np.prod([comp[(0 if len(comp)==4 else 4*i)+DNA.index(c[i])] for i in range(3)])
    pi=np.array([freq(c) for c in CODONS])
    pi/=pi.sum()
    q=np.zeros((61,61))
    for i,a in enumerate(CODONS):
        for j,b in enumerate(CODONS):
            changed=[k for k in range(3) if a[k]!=b[k]]
            if len(changed)!=1:continue
            k=changed[0]
            scale=kappa if {a[k],b[k]} in ({'A','G'},{'C','T'}) else 1
            if CODE[a]!=CODE[b]:scale*=omega
            target=pi[j] if base=='GY94' else comp[(0 if len(comp)==4 else k*4)+DNA.index(b[k])]
            q[i,j]=target*scale
    q-=np.diag(q.sum(axis=1))
    return q/(-pi@q.diagonal()),pi


def check(binary,work):
    def command(dt, model, sequences, args=(), mode='evaluate'):
        fa=work/'alignment'
        fa.write_text(''.join(f'>{k}\n{v}\n' for k,v in sequences.items()))
        return [str(binary),mode,'--species-tree',str(EX/'species.nwk'),'--gene-tree',str(EX/'initial_gene.nwk'),
                '--mapping',str(EX/'gene_to_species.tsv'),'--alignment',str(fa),'--datatype',dt,'--model',model,*args]
    def run(*params):return json.loads(subprocess.check_output(command(*params)))
    tree=(EX/'initial_gene.nwk').read_text()
    codons=fasta(EX/'family.codon.fasta')
    codons['A1']='GCN---'+codons['A1'][6:]
    errors=[]
    for base in ['GY94','MG94']:
        for variant,n in [('F1X4',4),('F3X4',12),('F61',61)]:
            if base=='MG94' and n==61:continue
            freq=np.arange(1.,n+1).reshape(-1,61 if n==61 else 4)
            freq=(freq/freq.sum(axis=1,keepdims=True)).ravel()
            model=f'{base}+{variant}+G2+I'
            doc=run('codon',model,codons,['--codon-frequencies',','.join(map(str,freq)),
                    '--reconciliation','none','--parameter-mode','fixed','--omega','.37','--kappa','2.6'])
            q,pi=codon_q(base,freq,2.6,.37)
            assert np.max(abs(q-np.array(doc['substitution_Q']).reshape(61,61)))<2e-12
            np.testing.assert_allclose(pi,doc['model']['frequencies'],rtol=1e-12)
            assert np.max(abs(pi@q))<2e-15 and np.max(abs(pi[:,None]*q-q.T*pi))<2e-15
            m=doc['model']
            errors.append(abs(pruned(q,pi,codons,CODONS,tree,m['category_rates'],m['category_weights'])-doc['scores']['log_sequence']))
    assert max(errors)<1e-8,errors
    result={'codon_variants':len(errors),'max_codon_abs_error':max(errors)}
    mids=midpoints(tree)
    for dt,model,root_model,alphabet in [('aa','LG','nq.pfam',AA),('dna','JC','unrest',DNA)]:
        seq=fasta(EX/f'family.{dt}.fasta')
        seq['B1']=('BZ' if dt=='aa' else 'RN')+seq['B1'][2:]
        doc=run(dt,model,seq,['--reconciliation','DTL','--parameter-mode','fixed',
                '--dtl-parameters',str(EX/'reconciliation/native-x1/rates.json'),
                '--root-model',root_model,'--root-evidence','joint'])
        roots=doc['root_support']['roots']
        assert len(roots)==len(mids)
        errors=[]
        for e in roots:
            t=mids[summary(parse(e['gene_tree_newick']))[3]]
            if dt=='aa':
                raw=(ROOT/'include/aioi/detail/nq_pfam.hpp').read_text().split('nq_pfam{')[1].split('};')[0]
                q,pi=generator(np.fromstring(raw.rstrip().rstrip(','),sep=',').reshape(20,20))
                ll=e['log_sequence_nq_pfam']
            else:
                raw=np.zeros((4,4))
                raw[~np.eye(4,dtype=bool)]=e['unrest_relative_rates']
                assert e['unrest_relative_rates'][-1]==1 and e['unrest_evaluations']>0
                q,pi=generator(raw)
                ll=e['log_sequence_unrest']
            errors.append(abs(ll-pruned(q,pi,seq,alphabet,t)))
        assert max(errors)<1e-7,(root_model,errors)
        result[root_model]={'roots':len(errors),'max_abs_error':max(errors)}
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    with TemporaryDirectory() as tmp:check(Path(sys.argv[1]).resolve(),Path(tmp))
