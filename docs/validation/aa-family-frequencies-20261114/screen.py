from collections import defaultdict
import json
from pathlib import Path
import re
import sys

import numpy as np
from scipy.linalg import expm
from scipy.special import gammainc, gammaincinv

repository, archive, work = map(Path, sys.argv[1:])
sys.path.insert(0, str(repository/"benchmarks/generax"))
from trees import parse

source = (repository/"include/aioi/detail/empirical_aa.hpp").read_text()
def array(name):
    match = re.search(name+r"\{([^}]+)\}", source)
    return np.array([float(x) for x in match[1].split(",") if x.strip()])

table = array("wag_frequencies")
table /= table.sum()
exchange = np.zeros((20,20))
exchange[np.triu_indices(20,1)] = array("wag_exchangeabilities")
exchange += exchange.T
rates = 4*np.diff(gammainc(1.7, gammaincinv(.7, np.linspace(0,1,5))))

def matrices(nodes, root, pi):
    q = exchange*pi
    np.fill_diagonal(q,-q.sum(axis=1))
    q /= -np.dot(pi,q.diagonal())
    return {i:np.stack([expm(q*(node["length"]*rate)) for rate in rates])
            for i,node in enumerate(nodes) if i!=root}

def generate(nodes, root, n, pi, rng):
    branches = matrices(nodes,root,pi)
    cats = rng.integers(0,len(rates),size=n)
    observations = {}
    def visit(i, ancestral):
        x = ancestral
        if i!=root:
            probabilities = branches[i][cats,ancestral,:]
            x = np.minimum((rng.random(n)[:,None]>np.cumsum(probabilities,axis=1)).sum(axis=1),19)
        if nodes[i]["children"]:
            for child in nodes[i]["children"]:
                visit(child,x)
        else:
            observations[i] = x
    visit(root,rng.choice(20,size=n,p=pi))
    return observations

def score(nodes, root, observations, split, pi):
    branches = matrices(nodes,root,pi)
    onehot = np.eye(20)
    def visit(i):
        if not nodes[i]["children"]:
            return onehot[observations[i][split:]][None,:,:]
        a,b=nodes[i]["children"]
        return np.einsum("kij,ksj->ksi",branches[a],visit(a))*np.einsum("kij,ksj->ksi",branches[b],visit(b))
    # At most 12 tips in the preregistered screen, so products stay representable.
    prob = (visit(root)@pi).mean(axis=0)
    assert np.isfinite(prob).all() and (prob>0).all()
    return float(np.log(prob).mean())

cohort = defaultdict(list)
for case in sorted(json.loads((archive/"simulation/manifest.json").read_text()),key=lambda r:r["family"]):
    if case["generator"]=="gamma" and case["datatype"]=="aa":
        cohort[case["transfer"]].append(case)
cases = [c for transfer in sorted(cohort) for c in cohort[transfer][:12]]
assert len(cases)==24 and len(cohort)==2
rows=[]
for case in cases:
    nodes,root=parse(case["tree"])
    assert 6<=sum(not n["children"] for n in nodes)<=12
    split=case["sites"]*4//5
    seeds=np.random.SeedSequence(case["seed"]+914503).spawn(3)
    tilted=table*np.exp(np.random.default_rng(seeds[0]).normal(0,.55,20))
    tilted/=tilted.sum()
    for i,(name,truth) in enumerate((("WAG",table),("family_tilted",tilted)),1):
        observed=generate(nodes,root,case["sites"],truth,np.random.default_rng(seeds[i]))
        counts=np.bincount(np.concatenate([states[:split] for states in observed.values()]),minlength=20)
        estimated=(counts+20*table)/(counts.sum()+20)
        old=score(nodes,root,observed,split,table)
        new=score(nodes,root,observed,split,estimated)
        rows.append({"family":case["family"],"generator":name,"heldout_sites":case["sites"]-split,
                     "baseline":old,"candidate":new,"delta":new-old,"status":"success"})
summary={}
rng=np.random.default_rng(914504)
for name in ("WAG","family_tilted"):
    delta=np.array([r["delta"] for r in rows if r["generator"]==name])
    means=rng.choice(delta,(10000,len(delta)),replace=True).mean(axis=1)
    summary[name]={"families":len(delta),"mean_delta_nats_per_site":float(delta.mean()),
                   "ci95":np.quantile(means,[.025,.975]).tolist()}
result={"success":len(rows),"summary":summary,"passed":len(rows)==48 and
        summary["family_tilted"]["ci95"][0]>0 and summary["WAG"]["mean_delta_nats_per_site"]>-.03}
(work/"aa-frequency-screen-results.json").write_text(json.dumps(result|{"rows":rows},indent=2)+"\n")
print(json.dumps(result))
