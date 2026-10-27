"""Recreate synthetic AA controls and verify their registered SHA-256 hashes."""
import argparse,hashlib,json,random
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=Path(__file__).resolve().parents[2]);o=p.parse_args()
suite=json.loads(Path(__file__).with_name('suite.json').read_text())
def balanced(labels):
 if len(labels)==1:return labels[0]+':0.1'
 m=len(labels)//2;return '('+balanced(labels[:m])+','+balanced(labels[m:])+'):0.1'
for cell in suite['cells']:
 paths={k:o.data_root/v for k,v in cell['paths'].items()}
 if not all(path.exists() for path in paths.values()):
  assert not any(path.exists() for path in paths.values()),'Preserve incomplete prior inputs in a separate epoch'
  next(iter(paths.values())).parent.mkdir(parents=True,exist_ok=False)
  genes=['g'+str(i) for i in range(cell['genes'])];species=['S'+str(i) for i in range(cell['species'])]
  paths['species'].write_text(balanced(species)+';\n');paths['initial'].write_text(balanced(genes)+';\n')
  paths['mapping'].write_text('gene\tspecies\n'+''.join(g+'\t'+species[i%len(species)]+'\n' for i,g in enumerate(genes)))
  rng=random.Random(cell['seed']);alphabet='ACDEFGHIKLMNPQRSTVWY'
  with paths['alignment'].open('w') as stream:
   for gene in genes:stream.write('>'+gene+'\n'+''.join(alphabet[rng.randrange(20)] for _ in range(cell['sites']))+'\n')
 assert {k:hashlib.sha256(path.read_bytes()).hexdigest() for k,path in paths.items()}==cell['sha256']
print('All three synthetic controls match the registered hashes')
