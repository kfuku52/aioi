"""Check FreeRate CLI, independent pruning, fixed replay and optional IQ-TREE parity."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import jsonschema
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
from edge_speed_aa_verify import fasta, independent


def csv(values):
    return ",".join(format(v, ".17g") for v in values)


def run_oracle(binary, work, iqtree):
    source = ROOT/"examples"
    schema = json.loads((ROOT/"schemas/run.schema.json").read_text())
    checks = []

    def evaluate(model, datatype, extra=(), code=0, infer=False, tree=None, alignment=None):
        alignment = alignment or source/f"family.{datatype}.fasta"
        tree = tree or source/"initial_gene.nwk"
        argv = [str(binary),"infer" if infer else "evaluate","--species-tree",str(source/"species.nwk"),
                "--gene-tree",str(tree),"--alignment",str(alignment),"--mapping",str(source/"gene_to_species.tsv"),
                "--datatype",datatype,"--model",model,"--reconciliation","none","--root-support","off",*extra]
        p = subprocess.run(argv,capture_output=True,text=True,timeout=90)
        assert p.returncode==code, (p.returncode,model,extra,p.stderr)
        if code:
            return None
        row = json.loads(p.stdout)
        jsonschema.validate(row,schema)
        return row

    def fixed(model,datatype,rates=None,weights=None,**kw):
        args = ["--parameter-mode","fixed"]
        if rates is not None:
            args += ["--free-rate-rates",csv(rates),"--free-rate-weights",csv(weights)]
        if "+I" in model:
            args += ["--invariant-fraction",".23"]
        return evaluate(model,datatype,args,**kw)

    def likelihood(row):
        return row["scores"]["log_sequence"]

    for base,datatype in (("JC","dna"),("HKY","dna"),("GTR","dna"),("LG","aa"),("WAG","aa")):
        source_alignment=source/f"family.{datatype}.fasta"
        data=fasta(source_alignment)
        names=sorted(data)
        data[names[0]]= ("NR" if datatype=="dna" else "XB")+data[names[0]][2:]
        data[names[1]]= "-?"+data[names[1]][2:]
        alignment=work/f"ambiguity-{datatype}.fasta"
        alignment.write_text("".join(f">{name}\n{seq}\n" for name,seq in data.items()))
        tree=work/"short.nwk"
        text=(source/"initial_gene.nwk").read_text()
        tree.write_text(re.sub(r":\d+(?:\.\d+)?",":1e-9",text,count=1))
        for suffix,rates,weights in (("R4",[0,.2,.2,3],[2,1,3,4]),
                                     ("R4+I",[3,.2,.2,0],[4,3,1,2]),
                                     ("R2",[0,1],[.999999,1e-6])):
            model=base+"+"+suffix
            row=fixed(model,datatype,rates,weights,tree=tree,alignment=alignment)
            m=row["model"]
            assert m["gamma_shape"] is None and len(m["category_rates"])==len(rates)+("+I" in model)
            assert np.isclose(sum(m["category_weights"]),1,atol=1e-13,rtol=0)
            assert np.isclose(np.dot(m["category_rates"],m["category_weights"]),1,atol=1e-13,rtol=0)
            order=np.lexsort((weights,rates))
            raw_rates,raw_weights=np.array(rates)[order],np.array(weights)[order]
            raw_weights=raw_weights/raw_weights.sum()
            raw_rates=raw_rates/np.dot(raw_rates,raw_weights)
            if "+I" in model:
                raw_rates=np.r_[0,raw_rates/.77]
                raw_weights=np.r_[.23,raw_weights*.77]
            assert np.allclose(m["category_rates"],raw_rates,rtol=1e-14,atol=1e-14)
            assert np.allclose(m["category_weights"],raw_weights,rtol=1e-14,atol=1e-14)
            oracle=independent(tree.read_text(),data,m)
            reverse=fixed(model,datatype,rates[::-1],weights[::-1],tree=tree,alignment=alignment)
            assert m["category_rates"]==reverse["model"]["category_rates"]
            assert m["category_weights"]==reverse["model"]["category_weights"]
            assert likelihood(row)==likelihood(reverse)
            assert abs(oracle-likelihood(row))<1e-7, (model, oracle, likelihood(row), m)
            checks.append({"model":model,"independent_error":abs(oracle-likelihood(row))})
        assert likelihood(fixed(base+"+R1",datatype,[2],[9]))==likelihood(fixed(base,datatype))
        assert likelihood(fixed(base+"+R1+I",datatype,[2],[9]))==likelihood(fixed(base+"+I",datatype))
        gamma=fixed(base+"+G4",datatype)
        free=fixed(base+"+R4",datatype,gamma["model"]["category_rates"],gamma["model"]["category_weights"])
        assert abs(likelihood(gamma)-likelihood(free))<1e-10

    cases = [
        ("JC+R4",["--parameter-mode","fixed"],2),
        ("JC+R2",["--free-rate-rates","1,2"],2),
        ("JC+R2",["--free-rate-rates","0,0","--free-rate-weights","1,1"],2),
        ("JC+R2",["--free-rate-rates","1,2","--free-rate-weights","1,0"],2),
        ("JC+R2",["--free-rate-rates","1,-2","--free-rate-weights","1,1"],2),
        ("JC+R2",["--free-rate-rates","1,2,3","--free-rate-weights","1,1"],2),
        ("JC+G4+R4",[],2),
        ("JC",["--free-rate-rates","1","--free-rate-weights","1"],3),
        ("JC+R4",["--gamma-shape","1"],3),
    ]
    for model,opts,code in cases:
        evaluate(model,"dna",opts,code)

    ml=[]
    for model,datatype in (("JC+R4","dna"),("LG+R4+I","aa")):
        initial=fixed(model,datatype,[.2,.8,1.3,2],[.2,.3,.4,.1])
        pi_args=["--invariant-fraction",".23"] if "+I" in model else []
        start=["--free-rate-rates",".2,.8,1.3,2","--free-rate-weights",".2,.3,.4,.1",*pi_args]
        fitted=evaluate(model,datatype,start)
        assert likelihood(fitted)>likelihood(initial)+1e-6
        prefix=work/f"fit-{datatype}"
        inferred=evaluate(model,datatype,["--prefix",str(prefix),"--max-evaluations","500000",
                                          "--max-rounds","200",*start],infer=True)
        result_tree=prefix.with_suffix(".gene_tree.nwk")
        m=inferred["model"]
        offset=int("+I" in model)
        replay_opts=["--parameter-mode","fixed",
                     "--free-rate-rates",csv(m["category_rates"][offset:]),
                     "--free-rate-weights",csv(m["category_weights"][offset:])]
        if offset:
            replay_opts += ["--invariant-fraction",str(m["invariant_fraction"])]
        replay=evaluate(model,datatype,replay_opts,tree=result_tree)
        assert abs(likelihood(replay)-likelihood(inferred))<1e-8
        oracle=independent(result_tree.read_text(),fasta(source/f"family.{datatype}.fasta"),m)
        assert abs(oracle-likelihood(inferred))<1e-7
        ml.append({"model":model,"fixed_tree_gain":likelihood(fitted)-likelihood(initial),
                   "fixed_tree_ml":likelihood(fitted),"replay_error":abs(likelihood(replay)-likelihood(inferred))})

    external=[]
    if iqtree:
        for datatype,base in (("dna","JC"),("aa","LG")):
            for opt in ("fixed","fixed+I","ml"):
                invariant=opt=="fixed+I"
                model=base+"+R4"+("+I" if invariant else "")
                if opt.startswith("fixed"):
                    rates=[.2,.8,1.3,2]
                    weights=[.2,.3,.4,.1]
                    row=fixed(model,datatype,rates,weights)
                    model=base+("+I{0.23}" if invariant else "")+"+R4{"+csv([v for pair in zip(weights,rates) for v in pair])+"}"
                else:
                    row=evaluate(model,datatype)
                prefix=work/f"iq-{datatype}-{opt}"
                argv=[str(iqtree),"-s",str(source/f"family.{datatype}.fasta"),"-te",
                      str(source/"initial_gene.nwk"),"-blfix","-keep-ident","-m",model,"-n","0","-nt","1","-pre",str(prefix)]
                p=subprocess.run(argv,capture_output=True,text=True,timeout=90)
                if p.returncode and opt=="ml" and "Fixing branch lengths not supported" in p.stderr:
                    external.append({"datatype":datatype,"mode":opt,"status":"unsupported_fixed_lengths",
                                     "aioi":likelihood(row)})
                    continue
                assert p.returncode==0, (argv,p.returncode,p.stderr)
                report=prefix.with_suffix(".iqtree").read_text()
                score=float(re.search(r"Log-likelihood of the tree: ([-+\d.]+)",report).group(1))
                delta=likelihood(row)-score
                if opt.startswith("fixed"):
                    assert abs(delta)<.0001,(datatype,score,likelihood(row))
                external.append({"datatype":datatype,"mode":opt,"iqtree":score,"aioi":likelihood(row),
                                 "aioi_minus_iqtree":delta})
    return {"fixed":checks,"invalid_cases":len(cases),"ml":ml,"iqtree":external}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi",required=True,type=Path)
    p.add_argument("--iqtree",type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="aioi-free-rate-reference-") as tmp:
        report=run_oracle(a.aioi.resolve(),Path(tmp),a.iqtree.resolve() if a.iqtree else None)
    report["aioi_sha256"]=hashlib.sha256(a.aioi.read_bytes()).hexdigest()
    if a.iqtree:
        report["iqtree_sha256"]=hashlib.sha256(a.iqtree.read_bytes()).hexdigest()
    a.output.write_text(json.dumps(report,indent=2)+"\n")
