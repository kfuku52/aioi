from pathlib import Path
import sys

work=Path(sys.argv[1])

def topology(labels, skewed=False):
    if len(labels)==1:
        return labels[0]+":.01"
    half=max(1,len(labels)//(4 if skewed else 2))
    return "("+topology(labels[:half],skewed)+","+topology(labels[half:],skewed)+"):.01"

for n, skewed in ((1,False),(24,False),(256,False),(512,True)):
    path=work/f"n{n}"
    path.mkdir(exist_ok=True)
    labels=[f"gene_{i:05}" for i in range(n)]
    (path/"G.nwk").write_text(topology(labels,skewed)+";\n")
    (path/"S.nwk").write_text("S;\n")
    (path/"A.fasta").write_text("".join(f">{x}\nACGTACGT\n" for x in labels))
    (path/"M.tsv").write_text("gene\tspecies\n"+"".join(f"{x}\tS\n" for x in labels))
    (path/"rates.json").write_text('{"duplication":0.4,"transfer":0,"loss":0.1}\n')
