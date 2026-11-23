"""Check coding/starting-tree identity independently of the construction and run."""
import argparse
from collections import defaultdict, Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/real-matched-cds-20261121'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verify(archive=None):
    inputs=OUT/'inputs.jsonl.gz'
    seal=json.loads((OUT/'input-seal.json').read_text())
    assert digest(inputs)==seal['sha256'] and digest(HERE/'design.md')==seal['design']
    code=re.search(r'translation="([A-Z*]{64})"',(ROOT/'src/sequence/codon.cpp').read_text())[1]
    table=dict(zip(map(''.join,product('ACGT',repeat=3)),code))
    table['---']='-'
    groups=defaultdict(dict)
    for line in gzip.open(inputs,'rt'):
        row=json.loads(line)
        assert row['type'] not in groups[row['family']]
        groups[row['family']][row['type']]=row
    def fasta(s):
        return {part.splitlines()[0]:''.join(part.splitlines()[1:]).upper()
                for part in s.strip().split('>')[1:]}
    exact=[];alternate=[];tips=0;sites=0;counts=Counter()
    for family,types in groups.items():
        sample=next(iter(types.values()))
        counts[(sample['condition'],sample['matched'])]+=1
        if not sample['matched']:
            assert len(types)==1
            continue
        d,p,c=(types[k] for k in ('dna','aa','codon'))
        assert d['fasta']==c['fasta']
        for k in ['initial','mapping','species']:
            assert d[k]==p[k]==c[k]
        aa=fasta(p['fasta']);dna=fasta(d['fasta'])
        assert set(aa)==set(dna)==set(d['mapping'])
        for g,s in dna.items():
            assert len(s)==3*len(aa[g])
            triplets=re.findall('...',s)
            assert all('-' not in t or t=='---' for t in triplets)
            assert ''.join(table.get(t,'X') for t in triplets)==aa[g] and '*' not in aa[g]
            sites+=len(triplets)
        tips+=len(dna)
        if archive and sample['condition']=='yeast':
            past=fasta((archive/'confirmation'/family/'full.fasta').read_text())
            (exact if past==aa else alternate).append(family)
    return dict(families=seal['families'],planned_views=seal['rows'],
                cohorts=[dict(name=k,matched=paired,n=v) for (k,paired),v in sorted(counts.items())],
                verified_triplet_columns_across_tips=sites,verified_tip_sequences=tips,
                same_start_species_map=True,dna_codon_bytes_equal=True,translations_exact=True,
                historical_yeast_alignment_identical=len(exact),new_mafft_alignment_differs=alternate)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--yeast-archive',type=Path)
    result=verify(p.parse_args().yeast_archive)
    (OUT/'input-verification.json').write_text(json.dumps(result,indent=2)+'\n')
