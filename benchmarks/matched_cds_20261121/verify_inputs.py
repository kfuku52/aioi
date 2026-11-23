"""Reconstruct and verify the exact inputs in the execution plan, family by family."""
from itertools import product
import json
import re
from statistics import median

from run import OUT, ROOT, SOURCE, INPUT_SHA, digest, rows_by_family, sha
from trees import nj_start

def verify():
    plan=json.loads((OUT/'manifest.json').read_text())
    assert INPUT_SHA==sha(SOURCE/'inputs.jsonl.gz')==plan['panel']
    original=rows_by_family(SOURCE/'inputs.jsonl.gz')
    index={(p['family'],p['start'],p['type']):p['input'] for p in plan['plan']}
    assert len(index)==len(plan['plan'])==720
    table=re.search(r'translation="([A-Z*]{64})"',(ROOT/'src/sequence/codon.cpp').read_text())[1]
    coding=dict(zip(map(''.join,product('ACGT',repeat=3)),table))
    tips=0
    variable_codon=[]; synonymous_columns=[]
    for family,r in original.items():
        # Parse FASTA as records and rebuild the translated bytes in source order.
        dna={}
        for entry in r['fasta'].strip().split('>')[1:]:
            name,*lines=entry.strip().splitlines()
            assert name not in dna
            dna[name]=''.join(lines)
        assert set(dna)==set(r['mapping'])
        tips+=len(dna)
        translated={}
        codons={}
        for tip,nt in dna.items():
            assert len(nt)==900
            codons[tip]=re.findall('...',nt)
            translated[tip]=''.join(coding[t] for t in codons[tip])
            assert ''.join(codons[tip])==nt and len(translated[tip])==300 and '*' not in translated[tip]
        n_variable=n_syn=0
        for column in zip(*codons.values()):
            if len(set(column))>1:
                n_variable+=1
                n_syn+=len({coding[t] for t in column})==1
        variable_codon.append(n_variable)
        synonymous_columns.append(n_syn)
        aa_fasta=''.join(f'>{name}\n{seq}\n' for name,seq in translated.items())
        seed=r['seed']+8201
        starts={'dna':nj_start(dna,seed),'aa':nj_start(translated,seed),'codon':nj_start(codons,seed)}
        assert starts['codon']==r['initial']
        for dt in starts:
            for design in ('common','own'):
                observed=dict(r,type=dt,fasta=aa_fasta if dt=='aa' else r['fasta'],
                              initial=starts['aa'] if design=='common' else starts[dt])
                assert digest(observed)==index[family,design,dt]
    result=dict(families=len(original),tip_sequences=tips,translated_triplets=300*tips,
                verified_plan_entries=len(index),source_sha256=INPUT_SHA,
                identical_dna_codon_fasta=True,all_translations_exact=True,
                identical_common_start_newick=True,
                variable_codon_columns=sum(variable_codon),
                variable_codon_columns_invariant_in_translation=sum(synonymous_columns),
                median_family_fraction_invariant_after_translation=median(s/v for s,v in zip(synonymous_columns,variable_codon) if v))
    (OUT/'input-verification.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':verify()
