"""One terminal backbone replacement, integrated over distinct pulse histories."""
import argparse
from collections import Counter
from itertools import permutations
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generax'))
from trees import parse

def topology(nwk):
    nodes,root=parse(nwk)
    def visit(i):
        n=nodes[i]
        return tuple(map(visit,n['children'])) if n['children'] else n['label']
    return visit(root)

def scaffold(tree, donor=None, recipient=None):
    if isinstance(tree,str):
        if tree==recipient:
            return ''
        if tree==donor:
            return '('+','.join(sorted((donor,recipient)))+')'
        return tree
    children=sorted(filter(None,(scaffold(c,donor,recipient) for c in tree)))
    return '('+','.join(children)+')' if len(children)==2 else children[0]

def posteriors(labels,species,loglik):
    tree=topology(species)
    pairs=[None,*permutations(sorted(labels),2)]
    candidate=[scaffold(tree,*(pair or (None,None)))+';' for pair in pairs]
    unique=list(dict.fromkeys(candidate))
    scores=loglik(unique)
    assert len(scores)==len(unique)
    lookup=dict(zip(unique,scores))
    logits=[lookup[c]-math.log(2 if i==0 else 2*(len(pairs)-1)) for i,c in enumerate(candidate)]
    best=max(logits)
    if not math.isfinite(best):
        raise ValueError('no finite pulse or ordinary scaffold')
    values=[math.exp(v-best) for v in logits]
    total=sum(values)
    return pairs,[v/total for v in values],lookup[candidate[0]],len(unique)

def supplement(scoring,folder,paths,st,base,ordinary_ll):
    mapping=dict(line.split('\t') for line in Path(paths['mapping']).read_text().splitlines()[1:])
    counts=Counter(mapping.values())
    tree=topology(Path(paths['species']).read_text())
    def leaves(t):
        return [t] if isinstance(t,str) else leaves(t[0])+leaves(t[1])
    if set(leaves(tree))!=set(counts) or any(n!=1 for n in counts.values()):
        return dict(calls=base,eligible=False,evaluations=0)
    reverse={s:g for g,s in mapping.items()}
    fit=folder/'pulse-fit.nwk'
    fit.write_text(st['gene_tree'])
    def score(unique):
        p=subprocess.run([scoring,str(fit),paths['mapping'],*[str(st[k]) for k in ('duplication','transfer','loss','eta')]],
            input='\n'.join(unique)+'\n',capture_output=True,text=True,check=True)
        return list(map(float,p.stdout.splitlines()))
    pairs,weights,before,n=posteriors(reverse,Path(paths['species']).read_text(),score)
    assert abs(before-ordinary_ll)<1e-7,(before,ordinary_ll)
    maxp=max(weights[1:])
    best=[pair for pair,w in zip(pairs[1:],weights[1:]) if abs(w-maxp)<1e-12]
    addition=[]
    if len(best)==1 and maxp>=.35:
        donor,recipient=best[0]
        addition=[json.dumps([[reverse[donor]],[reverse[recipient]],[donor],[recipient]],separators=(',',':'))]
    return dict(eligible=True,calls=sorted(set(base+addition)),pulse=addition,p0=weights[0],best=maxp,
                tied=len(best),evaluations=n)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('score')
    parser.add_argument('input',type=Path)
    args=parser.parse_args()
    d=json.loads(args.input.read_text())
    print(json.dumps(supplement(args.score,args.input.parent,d['paths'],d['state'],d['base'],d['ll'])))
