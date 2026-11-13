import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.linalg import expm, eigvalsh

before, after = map(Path, sys.argv[1:])
result = [subprocess.check_output([p], text=True).splitlines() for p in (before,after)]
assert len(result[0])==len(result[1])==90
rows=[]
for first, second in zip(*result):
    old,new=first.split(),second.split()
    assert old[:4]==new[:4] and old[8:]==new[8:]
    model,mix,leaf,length=new[:4]
    length=float(length)
    aa=model in ("LG","WAG")
    alphabet="ARNDCQEGHILKMFPSTWYV" if aa else "ACGT"
    sequences=["ARNDQEGHKMFP","VRNDCESHKIYP","ARGDAEGHLMFP","ARNDCEGHRMFA"] if aa else [
        "ACGTAGGCATT","TGGTATGCCTT","ACGCATGCATC"]
    bits={name:np.array([[ch==x for x in alphabet] for ch in seq],dtype=float)
          for name,seq in zip("abcd",sequences)}
    n=len(alphabet)
    k=2+(mix!="0")
    params=np.array(list(map(float,new[8:])))
    pi=params[:n]
    q=params[n:n+n*n].reshape(n,n)
    rates,weights=np.split(params[n+n*n:],2)
    assert len(rates)==k
    sym=q*np.sqrt(pi[:,None]/pi[None,:])
    assert np.allclose(sym,sym.T,atol=1e-12)
    gap=-eigvalsh(sym)[-2]
    assert gap>1e-4

    def likelihood(t):
        tree=(("a",.22),("b",.37)),(("c",.24),("d",.11))
        left=tree[0]
        right=tree[1] if aa else (("c",.23),)
        effective=np.zeros(len(sequences[0]))
        for rate,weight in zip(rates,weights):
            def apply(p, d):
                if d>1e6:
                    assert d>100/gap
                    return np.broadcast_to((p@pi)[:,None],p.shape)
                return p@expm(q*d).T
            def tips(clade):
                p=np.ones_like(bits["a"])
                for name, branch in clade:
                    p*=apply(bits[name],(t if name==leaf else branch)*rate)
                return p
            if not aa:
                left=(("a",.14),("b",.13))
            lhs=apply(tips(left),(.19 if aa else .17)*rate)
            rhs=apply(tips(right),.09*rate) if aa else tips(right)
            effective+=weight*(lhs*rhs)@pi
        return np.log(effective).sum()

    want=likelihood(length)
    step=2e-5
    derivative=(likelihood(length*(1+step))-likelihood(length*(1-step)))/(2*step)
    old_values=list(map(float,old[4:8]))
    new_values=list(map(float,new[4:8]))
    assert np.allclose(new_values[:3],want,rtol=0,atol=2e-8),(new[:8],want)
    if length<1.49e308:
        assert abs(derivative-new_values[3])<=2e-7,(new[:8],derivative)
    rows.append({"model":model,"mixture":int(mix),"leaf":leaf,"length":length,
                 "before":old_values,"after":new_values,"expected_likelihood":want,
                 "expected_relative_derivative":derivative})
assert any(abs(r["before"][0]-r["expected_likelihood"])>1e-4 for r in rows)
print(json.dumps(rows,indent=2))
