from pathlib import Path
import json,subprocess,sys
binary=Path(sys.argv[1])
base=[binary,"evaluate","--species-tree","examples/species.nwk","--gene-tree","examples/initial_gene.nwk","--alignment","examples/family.dna.fasta","--mapping","examples/gene_to_species.tsv","--datatype","dna","--model","GTR","--reconciliation","none","--parameter-mode","fixed"]
rows=[]
for rate in (".75","7.5e-310","7.5e-320","5e-324","1.79e308"):
 r=subprocess.run([*base,"--exchangeabilities",",".join([rate]*6)],capture_output=True,text=True)
 j=json.loads(r.stdout) if r.stdout else {}
 rows.append({"rate":rate,"exit":r.returncode,"error":r.stderr.strip(),"scores":j.get("scores"),"Q":j.get("substitution_Q")})
print(json.dumps(rows,indent=2))
