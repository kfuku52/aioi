from pathlib import Path
import random
import sys

work = Path(sys.argv[1])

def tree(names, skew, length):
    if len(names) == 1:
        return f"{names[0]}:{length()}"
    half = max(1, len(names)//(3 if skew else 2))
    return f"({tree(names[:half],skew,length)},{tree(names[half:],skew,length)}):{length()}"

for n in (64, 1024, 4096, 8192):
    path = work / f"n{n}"
    path.mkdir(exist_ok=True)
    rng = random.Random(209581+n)
    names = [f"sample_{i:05d}_transcript" for i in range(n)]
    independent = n >= 4096
    order = rng.sample(names, len(names)) if independent else names
    def length():
        return .06+rng.random()*.08 if independent else .1
    (path/"G.nwk").write_text(tree(order, independent, length)+";\n")
    (path/"S.nwk").write_text("S;\n")
    patterns = ("ACGTACGT", "ACTTACGT", "GCGTACGT", "ACGTCCGT")
    (path/"A.fasta").write_text("".join(
        f">{x}\n{rng.choice(patterns) if independent else patterns[0]}\n" for x in names))
    (path/"M.tsv").write_text("gene\tspecies\n"+"".join(f"{x}\tS\n" for x in names))
    (path/"rates.json").write_text('{"duplication":0.4,"transfer":0,"loss":0.1}\n')
