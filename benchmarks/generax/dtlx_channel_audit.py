"""Independent forward sampler vs exact-rational channel distribution."""
import importlib.util,json,math
from collections import Counter
from fractions import Fraction
from pathlib import Path
import numpy as np
from dtlx_generate import forward_x1,topology,jc_sequences,dump

spec=importlib.util.spec_from_file_location('oracle',Path('reference/verify_x1_channel.py'));oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def nested(t,counter):
    i=counter[0];counter[0]+=1
    return dict(id=i,label=t if isinstance(t,str) else '',length=.2,children=[] if isinstance(t,str) else [nested(c,counter) for c in t])
checks=[];draws=20000
for size in range(1,7):
    shapes=oracle.trees(tuple('abcdef'[:size]));indices=sorted({0,len(shapes)//2,len(shapes)-1})
    for index in indices:
        h=shapes[index];tree=nested(h,[0])
        for eta in [Fraction(0),Fraction(1,20),Fraction(1,5),Fraction(1,2),Fraction(1)]:
            rng=np.random.default_rng(20261052+size*1000+index*10+int(eta*100));observed=Counter()
            for _ in range(draws):
                blocks=[];g=forward_x1(tree,float(eta),rng,blocks);observed[topology(g)]+=1
                used=[v for b in blocks for v in [b['u'],b['v']]];assert len(used)==len(set(used))
            expected={topology(nested(t,[0])):float(p) for t,p in oracle.channel(h,eta)}
            assert set(observed)<=set(expected)
            deviations=[]
            for t,p in expected.items():
                delta=abs(observed[t]/draws-p);sigma=math.sqrt(p*(1-p)/draws)
                assert delta<=7*sigma+2/draws,(size,index,eta,p,delta)
                deviations.append(delta)
            checks.append(dict(leaves=size,shape=index,eta=float(eta),support=len(expected),max_absolute_frequency_delta=max(deviations)))
# JC transition sanity: two-tip divergence corresponds to total path 0.4.
h=nested(('a','b'),[0]);seq=jc_sequences(h,100000,np.random.default_rng(123));difference=sum(a!=b for a,b in zip(seq['a'],seq['b']))/100000
expected=.75*(1-math.exp(-4*.4/3));assert abs(difference-expected)<.006
result=dict(status='passed',sampled_conditions=len(checks),draws_per_condition=draws,draws=len(checks)*draws,nonoverlap_and_leaf_support=True,exact_rational_reference=True,eta_zero_identity=True,JC_pair_difference=difference,JC_pair_expected=expected,checks=checks)
dump(Path('docs/validation/dtlx-channel-audit.json'),result);print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
