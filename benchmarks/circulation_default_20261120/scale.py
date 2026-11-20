"""Fixed-tree reporting cost on larger constant-DNA alignments, two repeats per arm."""
from itertools import cycle
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
from confirm import measure, OUT, engine

def generate(folder,n,sites):
    rng=np.random.default_rng(380000+n+sites)
    seq={};mapping={}
    def visit(i,count,parent):
        length=.05+.15*rng.random()
        states=np.where(rng.random(sites)<np.exp(-4*length/3),parent,rng.integers(4,size=sites))
        if count==1:
            gene=f'g{i:03}';seq[gene]=''.join(np.array(list('ACGT'))[states]);mapping[gene]=f'S{i%8}'
            return f'{gene}:{length:.12g}'
        return f'({visit(i,count//2,states)},{visit(i+count//2,count//2,states)}):{length:.12g}'
    tree=visit(0,n,rng.integers(4,size=sites))
    (folder/'g').write_text(tree.rsplit(':',1)[0]+';')
    (folder/'s').write_text('(((S0,S1),(S2,S3)),((S4,S5),(S6,S7)));')
    (folder/'a').write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(seq.items())))
    (folder/'m').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
    (folder/'rates').write_text('{"duplication":0.1,"transfer":0.1,"loss":0.1}')

def main(old,new):
    rows=[]
    for n,sites in ((64,1000),(64,4000),(256,1000),(256,4000)):
        with TemporaryDirectory() as tmp:
            d=Path(tmp);generate(d,n,sites)
            costs={k:[] for k in ('reconciliation','old_joint','auto')}
            ref=None
            order=list(costs)
            for index,arm in enumerate(order+order[::-1]+order):
                exe=old if arm=='old_joint' else new
                args=[str(exe),'evaluate','--species-tree',str(d/'s'),'--gene-tree',str(d/'g'),
                      '--alignment',str(d/'a'),'--mapping',str(d/'m'),'--datatype','dna','--model','JC',
                      '--reconciliation','DTLX','--x-rate','fixed:0.1','--parameter-mode','fixed',
                      '--dtl-parameters',str(d/'rates'),'--support-draws','0']
                if arm!='auto':args+=['--root-evidence','joint' if arm=='old_joint' else arm]
                cost=measure(args,d/'out',d/'err')
                record=json.loads((d/'out').read_text())
                assert record['status']=='success'
                if arm=='old_joint':
                    ref=np.array([e['weight'] for e in record['root_support']['roots']])
                if arm=='auto' and ref is not None:
                    observed=[e['weight'] for e in record['root_support']['roots']]
                    assert np.max(abs(ref-observed))<1e-8
                if index>=3:costs[arm].append(cost)
            rows.append(dict(tips=n,sites=sites,costs=costs))
    (OUT/'scale.json').write_text(json.dumps(dict(binaries=list(map(engine,[old,new])),rows=rows),indent=2)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
