import hashlib
import pathlib
import random
import sys

work=pathlib.Path(sys.argv[1])
for name,kind,taxa,sites,wrap in (("independent-dna","ACGTN",1300,2400,72),("independent-aa","ARNDCQEGHILKMFPSTWYVXB",3500,2400,80)):
    rng=random.Random(682901)
    p=work/f"{name}.fa"
    with p.open("wb") as file:
        for i in range(taxa):
            file.write(f">g{i:05}\n".encode())
            seq="".join(rng.choices(kind,k=sites))
            for j in range(0,sites,wrap):
                file.write((seq[j:j+wrap]+"\n").encode())
    print(name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
