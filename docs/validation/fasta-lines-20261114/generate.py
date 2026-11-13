from pathlib import Path
import random
import sys

work=Path(sys.argv[1])
cases=(
    ("small",50,600,"ARNDCQEGHILKMFPSTWYV",60),
    ("dna",1000,2400,"ACGT",80),
    ("aa",3000,2400,"ARNDCQEGHILKMFPSTWYV",60),
)
for label,taxa,sites,alphabet,wrap in cases:
    rng=random.Random(6051491)
    with (work/f"{label}.fa").open("wb") as stream:
        for i in range(taxa):
            stream.write(f">g{i:05} optional header\r\n".encode())
            seq="".join(rng.choices(alphabet,k=sites))
            for j in range(0,sites,wrap):
                stream.write((seq[j:j+wrap]+"\r\n").encode())
