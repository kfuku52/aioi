"""Independent dense matrices and exhaustive founder conditioning."""
import argparse
import importlib.util
import itertools
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from scipy.linalg import expm
from trees import parse

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('trees_exact',ROOT/'reference/verify_x1_channel.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)

def raw(pop,gene):
    nodes,root=parse(gene);labels=sorted(n['label'] for n in nodes if not n['children'])
    bits={label:1<<i for i,label in enumerate(labels)};pairs={};clades={}
    def visit_gene(i):
        n=nodes[i]
        if not n['children']:mask=bits[n['label']]
        else:
            a,b=map(visit_gene,n['children']);mask=a|b;pairs[frozenset([a,b])]=mask
        clades[i]=mask;return mask
    visit_gene(root)
    def next_states(state):
        result=[]
        for a,b in itertools.combinations(state,2):
            if frozenset([a,b]) in pairs:result.append(tuple(sorted((set(state)-{a,b})|{pairs[frozenset([a,b])]})))
        return result
    def propagate(d,t):
        states=set(d);pending=list(states)
        while pending:
            for s in next_states(pending.pop()):
                if s not in states:states.add(s);pending.append(s)
        states=sorted(states);indices={s:i for i,s in enumerate(states)};Q=np.zeros((len(states),len(states)))
        for s in states:
            i=indices[s];Q[i,i]=-math.comb(len(s),2)
            for v in next_states(s):Q[i,indices[v]]+=1
        mass=np.array([d.get(s,0) for s in states])@expm(Q*t)
        return {s:max(0.,float(p)) for s,p in zip(states,mass) if p>0}
    def population(i):
        n=population_nodes[i]
        if not n['children']:d={tuple(sorted(bits[s] for s in n['samples'])):1.}
        else:
            d={():1.}
            for c in n['children']:
                joined={}
                for a,pa in d.items():
                    for b,pb in population(c).items():
                        s=tuple(sorted(a+b));joined[s]=joined.get(s,0)+pa*pb
                d=joined
        if i!=population_root:d=propagate(d,n['length'])
        if n['founder']:d={s:p for s,p in d.items() if len(s)<=1}
        return d
    population_nodes,population_root=pop
    cache={}
    def ancestral(s):
        if len(s)==1:return float(s[0]==clades[root])
        if len(s)<2:return 0.
        if s not in cache:cache[s]=sum(ancestral(v) for v in next_states(s))/math.comb(len(s),2)
        return cache[s]
    # Give the recursive function a separate name from the input tuple.
    return sum(p*ancestral(s) for s,p in population(population_root).items())

def write_pop(path,pop):
    nodes,root=pop;parents={c:i for i,n in enumerate(nodes) for c in n['children']}
    path.write_text('node\tparent\tlength\tfounder\tsamples\n'+''.join(
        f'{i}\t{parents.get(i,"-")}\t{n["length"]}\t{int(n["founder"])}\t{",".join(n["samples"]) or "-"}\n' for i,n in enumerate(nodes)))

def node(children=(),samples=(),length=0,founder=False):
    return dict(children=list(children),samples=list(samples),length=length,founder=founder)

def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    o=p.parse_args();o.output.mkdir(parents=True,exist_ok=True);checks=[]
    cases={
        'two-alleles':([node([1,2]),node(samples=['a','b'],length=.2),node(samples=['c'],length=4)],0),
        'non-ultrametric':([node([1,4]),node([2,3],length=.07),node(samples=['a'],length=.1),node(samples=['b'],length=.5),node([5,6],length=1.7),node(samples=['c'],length=3),node(samples=['d'],length=1)],0),
        'founder':([node([1,2]),node(samples=['a','b'],length=.4),node([3,4],length=.3,founder=True),node(samples=['c'],length=.1),node(samples=['d'],length=.1)],0),
        'nested-founder':([node([1,2]),node(samples=['a'],length=1),node([3,4],length=.4,founder=True),node(samples=['b'],length=.3),node([5,6],length=.2,founder=True),node(samples=['c'],length=.1),node(samples=['d'],length=.1)],0),
        'empty-mother':([node([1,2]),node(length=.5),node([3,4,5],length=.5,founder=True),node(samples=['a'],length=0),node(samples=['b'],length=0),node(samples=['c'],length=0)],0)}
    for tag,pop in cases.items():
        labels=sorted(s for n in pop[0] for s in n['samples']);trees={str(i):oracle.key(t)+';' for i,t in enumerate(oracle.trees(tuple(labels)))}
        raw_values={k:raw(pop,t) for k,t in trees.items()};denominator=sum(raw_values.values())
        sp=o.output/(tag+'.tsv');gp=o.output/(tag+'.genes.tsv');write_pop(sp,pop)
        gp.write_text(''.join(f'{k}\t{t}\n' for k,t in trees.items()))
        result=subprocess.run([str(o.executable.resolve()),str(sp),str(gp),'coalescent'],capture_output=True,text=True,timeout=30)
        assert result.returncode==0,result.stderr
        values=[json.loads(s) for s in result.stdout.splitlines()]
        error=max(abs(v['probability']-raw_values[v['id']]/denominator) for v in values)
        assert error<2e-11 and abs(sum(v['probability'] for v in values)-1)<2e-11
        assert max(abs(v['founder_probability']-denominator) for v in values)<2e-11
        checks.append(dict(case=tag,topologies=len(trees),maximum_error=error,founder_condition=denominator))
    record=dict(status='passed',checks=checks)
    (o.output/'verification.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))

if __name__=='__main__':main()
