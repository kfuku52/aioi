"""Independent quartet checks of the ancestral scaffold and circulation mixtures."""
import argparse
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.special import logsumexp
from pulse import posteriors, scaffold, topology
from inputs_study import ROOT, OUT
sys.path.insert(0,str(ROOT/'reference'))
from verify_circulation_roots import direct
from trees import parse, summary

def trees(tips):
    if len(tips)==1:
        yield tips[0]
        return
    for mask in range(1,(1<<len(tips))-1,2):
        a=[v for i,v in enumerate(tips) if mask&(1<<i)]
        b=[v for i,v in enumerate(tips) if not mask&(1<<i)]
        for x,y in itertools.product(trees(a),trees(b)):
            yield (x,y)

def forward(t,donor,recipient):
    # Propagate labeled terminal copies forward. The resident lineage at the
    # recipient goes extinct; the source produces two surviving descendants.
    if isinstance(t,str):
        if t==recipient: return []
        if t==donor: return ['('+','.join(sorted([donor,recipient]))+')']
        return [t]
    live=forward(t[0],donor,recipient)+forward(t[1],donor,recipient)
    return ['('+','.join(sorted(live))+')'] if len(live)==2 else live

def run(score,three):
    tips=list('ABCD')
    topologies=list(trees(tips))
    assert len({scaffold(t) for t in topologies})==15
    max_pdiff=0
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);mapping=p/'mapping';mapping.write_text('gene\tspecies\n'+''.join(g+'\t'+g+'\n' for g in tips))
        tree=p/'gene'; scores={}
        for g in topologies:
            tree.write_text(scaffold(g)+';')
            inventory=[scaffold(s)+';' for s in topologies]
            v=subprocess.check_output([score,tree,mapping,'.1','.1','.2','.2'],input='\n'.join(inventory)+'\n',text=True)
            scores=dict(zip(inventory,map(float,v.splitlines()),strict=True))
            for s in topologies:
                base=scaffold(s)+';'
                pairs,w,_,n=posteriors(tips,base,lambda sq:[scores[t] for t in sq])
                history=[.5*math.exp(scores[base])]
                for a,b in pairs[1:]:
                    z=forward(s,a,b)[0]
                    assert z==scaffold(s,a,b)
                    history.append(math.exp(scores[z+';'])/24)
                ref=np.array(history)/sum(history)
                max_pdiff=max(max_pdiff,float(np.max(np.abs(ref-w))))
                assert abs(sum(w)-1)<1e-12 and len(w)==13
        assert max_pdiff<1e-12
        tree.write_text('((A:0.01,B:0.7):0.2,(C:0.3,D:0.1):0.27);')
        species=p/'S';species.write_text('((A,B),(C,D));')
        rates=p/'rates';rates.write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
        rng=np.random.default_rng(382974)
        seq={g:''.join(rng.choice(list('ACGT'),size=81)) for g in tips}
        pi=np.array([.13,.21,.29,.37]); exch=np.array([[0,1,2,3],[1,0,4,5],[2,4,0,6],[3,5,6,0.]])
        ex=ROOT/'examples'
        allroots=None;err=0;inv=0
        for perm in itertools.permutations(range(4)):
            order=list(perm); abc='ACGT'; remap=str.maketrans(''.join(abc[k] for k in order),abc)
            sliced={g:s.translate(remap) for g,s in seq.items()}
            fa=p/'fa';fa.write_text(''.join(f'>{g}\n{s}\n' for g,s in sliced.items()))
            e=exch[np.ix_(order,order)]
            cmd=[three,'evaluate','--gene-tree',tree,'--species-tree',species,'--mapping',mapping,'--alignment',fa,
                 '--datatype','dna','--model','GTR','--frequencies',','.join(map(str,pi[order])),
                 '--exchangeabilities',','.join(map(str,e[np.triu_indices(4,1)])),'--parameter-mode','fixed',
                 '--dtl-parameters',rates,'--reconciliation','DTLX','--x-rate','fixed:.2','--root-evidence','joint']
            doc=json.loads(subprocess.check_output(cmd)); q=np.array(doc['substitution_Q']).reshape(4,4)
            values={summary(parse(v['gene_tree_newick']))[3]:v['log_sequence_circulation'] for v in doc['root_support']['roots']}
            if allroots is None:
                refs=[]
                for o in [[0,1,2,3],[0,1,3,2],[0,2,1,3]]:
                    rename=str.maketrans(''.join(abc[i] for i in o),abc)
                    refs.append(direct(tree.read_text(),{g:s.translate(rename) for g,s in sliced.items()},pi[o],q[np.ix_(o,o)]))
                allroots={k:logsumexp([v[k] for v in refs])-math.log(3) for k in refs[0]}
                reference=values
            err=max(err,max(abs(values[k]-allroots[k]) for k in values))
            inv=max(inv,max(abs(values[k]-reference[k]) for k in values))
        assert err<1e-7 and inv<1e-7
    return dict(quartet_species_trees=15,quartet_gene_trees=15,latent_histories_per_pair=13,
                scaffold_mixture_max_error=max_pdiff,base_permutations=24,roots=5,scipy_max_error=err,
                permutation_max_error=inv,status='pass')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('bin',type=Path);ap.add_argument('output',type=Path)
    a=ap.parse_args()
    a.output.write_text(json.dumps(run(a.bin/'scaffolds',a.bin/'aioi-three'),indent=2)+'\n')
