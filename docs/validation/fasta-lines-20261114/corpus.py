import json
from pathlib import Path
import random
import subprocess
import sys

work=Path(sys.argv[1])
rng=random.Random(71146)
fixtures=[
    ("dna", b""), ("dna", b">a\n"), ("dna", b"ACGT\n>a\nACGT"),
    ("dna", b">\nACGT"), ("dna", b">a description\nACGT\n>a duplicate\nACGT"),
    ("dna", b">a\nA\n>b\nAC"), ("dna", b">a\n?N-"),
    ("auto", b">a\nACGT"), ("auto", b">a\nARNDCEQ"),
    ("dna", b"\xef\xbb\xbf>a\r\nA C\r\n\t\r\nGT\r\n"),
    ("dna", b">\xe6\xa4\x8d\xe7\x89\xa9 descr\r\na Cg T"),
    ("codon", b">a\nGCN---TGY\n>b\nGCT---TGC"),
    ("codon", b">a\nGC---"), ("codon", b">a\nTAG"), ("aa", b">a\nBZJX???\n"),
    ("aa", b">a\n\x00ARND"), ("aa", b">a\n\x80ARND"),
    ("dna", b"\v\n>a\nACGT"), ("dna", b">a\nA\v\fC\tGT\r\n"),
    ("dna", b" >a\nACGT"), ("dna", b">a\n\x0b\r\nACGT"),
]
alphabet=b"ARNDCQEGHILKMFPSTWYVACGTXYZ?-.>\n\r\t \v\f\x00"
for i in range(220):
    datatype=rng.choice(("dna","aa","auto","codon","bogus"))
    content=bytearray(rng.choice((b">a\r\nACGT\r\n>b\r\nACGA\r\n",b">z\nARNDCQE\n")))
    for _ in range(rng.randrange(8)):
        pos=rng.randrange(len(content))
        content[pos]=rng.choice(alphabet)
    fixtures.append((datatype,bytes(content)))
counts={}
for datatype,content in fixtures:
    path=work/"corpus.fasta"
    path.write_bytes(content)
    commands=[[work/f"{arm}-probe",path,datatype,"1"] for arm in ("before","after")]
    outcomes=[]
    for command in commands:
        run=subprocess.run(command,capture_output=True)
        scientific=run.stdout.split()[0] if run.returncode==0 else run.stderr
        outcomes.append((run.returncode,scientific))
    assert outcomes[0]==outcomes[1],(datatype,content,outcomes)
    key="success" if outcomes[0][0]==0 else "rejected"
    counts[key]=counts.get(key,0)+1
(work/"corpus-summary.json").write_text(json.dumps(counts,indent=2)+"\n")
print(counts)
