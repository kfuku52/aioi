from pathlib import Path
import json
import math
import subprocess
import sys

import numpy as np
from scipy.linalg import expm

before,after=map(Path,sys.argv[1:])
sys.path.insert(0,str(Path("benchmarks/generax").resolve()))
from trees import parse

species=Path("examples/species.nwk")
gene=Path("examples/initial_gene.nwk")
alignment=Path("examples/family.dna.fasta")
mapping=Path("examples/gene_to_species.tsv")
nodes,root=parse(gene.read_text())
alphabet="ACGT"
characters={"A":"A","C":"C","G":"G","T":"T","N":"ACGT","?":"ACGT","-":"ACGT"}
observations={}
for item in alignment.read_text().split(">")[1:]:
    header,*seq=item.splitlines()
    observations[header.split()[0]]="".join(seq)
assert all(set(s)<=set(characters) for s in observations.values())

def evaluate(binary,pi,rates):
    call=[binary,"evaluate","--species-tree",species,"--gene-tree",gene,"--alignment",alignment,
          "--mapping",mapping,"--datatype","dna","--model","GTR","--reconciliation","none","--parameter-mode","fixed",
          "--frequencies",",".join(map(str,pi)),"--exchangeabilities",",".join(map(str,rates))]
    run=subprocess.run(call,capture_output=True,text=True,timeout=15)
    doc=json.loads(run.stdout) if run.stdout else {}
    return {"exit":run.returncode,"log_likelihood":doc.get("scores",{}).get("log_sequence"),
            "Q":doc.get("substitution_Q"),"reported":doc.get("model",{}).get("exchangeabilities"),
            "error":run.stderr.strip()}

def truth(pi,rates):
    q=np.zeros((4,4))
    entries=np.triu_indices(4,1)
    q[entries]=np.array(rates,dtype=float)/max(rates)
    q=(q+q.T)*np.array(pi)
    np.fill_diagonal(q,-q.sum(axis=1))
    q/=-np.dot(pi,q.diagonal())
    def partial(i):
        node=nodes[i]
        if not node["children"]:
            return np.array([[b in characters[c] for b in alphabet] for c in observations[node["label"]]],dtype=float)
        parts=[]
        for child in node["children"]:
            p=expm(q*nodes[child]["length"])
            parts.append(partial(child)@p.T)
        return parts[0]*parts[1]
    return q.flatten(),float(np.log(partial(root)@pi).sum())

rows=[]
for pi in ([.25]*4,[.12,.21,.27,.4],[.015625,.234375,.25,.5]):
    for ratios in ([1]*6,[1,2,3,4,5,6],[8,4,2,16,32,1]):
        q,ll=truth(pi,ratios)
        for shift in (0,-1020,-1030,-1070,-1074):
            rates=[math.ldexp(x,shift) for x in ratios]
            assert min(rates)>0
            arms={arm:evaluate(b,pi,rates) for arm,b in (("before",before),("after",after))}
            for r in arms.values():
                err=None
                if r["exit"]==0 and r["log_likelihood"] is not None:
                    err=abs(r["log_likelihood"]-ll)
                r["absolute_log_error"]=err
            new=arms["after"]
            assert new["exit"]==0 and np.allclose(new["Q"],q,rtol=1e-14,atol=1e-14) and new["absolute_log_error"]<1e-9,(pi,ratios,shift,arms)
            assert new["reported"]==rates
            rows.append({"pi":pi,"ratios":ratios,"shift":shift,"expected_log_likelihood":ll,"arms":arms})
print(json.dumps({"conditions":len(rows),"max_after_error":max(r["arms"]["after"]["absolute_log_error"] for r in rows),
                  "failed_before":sum(r["arms"]["before"]["exit"]!=0 for r in rows),"rows":rows},indent=2))
