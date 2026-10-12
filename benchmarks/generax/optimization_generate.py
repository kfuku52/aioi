"""Prespecified fresh evaluation cohort for the native optimization revision."""
import hashlib,json,sys
from pathlib import Path
import conditions_generate as generator

def design():
    rows=generator_original()
    for row in rows:
        row['families']=4 if row['suite'] in ['information','event-rates'] else 3 if row['suite']=='substitution' else 2 if row['suite']=='size' else 6
    return rows

generator_original=generator.design
generator.design=design
if __name__=='__main__':
    generator.main()
    directory=Path(sys.argv[sys.argv.index('--output')+1]).resolve()
    datasets=json.loads((directory/'datasets.json').read_text())
    for d in datasets:
        d['methods'].insert(2,'aioi_before')
        if d['repetitions']>1:d['repetitions']=len(d['methods'])
    (directory/'datasets.json').write_text(json.dumps(datasets,indent=2)+'\n')
    hashes={str(f.relative_to(directory)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(directory.rglob('*')) if f.is_file() and f.name!='input-sha256.json'}
    (directory/'input-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(json.dumps(dict(families=len({d['family'] for d in datasets}),inputs=len(datasets),commands=sum(len(d['methods'])*d['repetitions'] for d in datasets))))
