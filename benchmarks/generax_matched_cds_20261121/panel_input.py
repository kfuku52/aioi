"""Generate exactly one coding alignment per independent gene family."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys
from models import CODE,CODONS,recode,DECODE

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/generax-matched-cds-20261121'
sys.path.insert(0,str(HERE.parent/'rate_mixture_roots_20261121'))
from panel import standard,simulate,nj_start,save,records,sha,CODE as SIM_CODE

def fasta(seqs):
    return ''.join(f'>{k}\n{v}\n' for k,v in sorted(seqs.items()))

def encode_views(row):
    entries=row['cds'].strip().split('>')[1:]
    dna={x.splitlines()[0]:''.join(x.splitlines()[1:]) for x in entries}
    assert len(entries)==len(dna)==len(row['mapping']) and set(dna)==set(row['mapping'])
    aa={};enc={}
    for g,v in dna.items():
        assert len(v)==900
        enc[g]=recode(v)
        aa[g]=''.join(CODE[DECODE[c]] for c in enc[g])
        assert len(aa[g])==300 and '*' not in aa[g]
    assert row['cds']==fasta(dna)
    return dict(dna=row['cds'],codon=row['cds'],aa=fasta(aa),multistate=fasta(enc)),aa

def main():
    cfg=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    cfg['seeds']['master']=1617000000
    cfg['species']=8
    cfg['admission'].update(genes_min=6,genes_max=12,observed_species_min=4)
    assert CODE==SIM_CODE and len(CODONS)==61
    rows=[]
    for g in range(2):
        for i in range(6):
            for rep in range(10):
                history=standard(cfg,g,i,rep)
                c=simulate(history,'codon',rep)
                row={k:c[k] for k in ('family','seed','generator','regime','condition','species','true_tree','mapping')}
                row.update(cds=c['fasta'],rep=rep,truth=history['truth'],copy_tree=history['copy_tree'])
                inputs,aa=encode_views(row)
                row['initial']=nj_start(aa,c['seed']+8201)
                row['view_sha']={k:hashlib.sha256(v.encode()).hexdigest() for k,v in inputs.items()}
                rows.append(row)
    assert len(set(r['family'] for r in rows))==len(set(r['seed'] for r in rows))==120
    assert Counter(r['condition'] for r in rows)=={'directional':60,'reversible':60}
    target=OUT/'inputs.jsonl.gz';save(target,rows)
    (OUT/'seal.json').write_text(json.dumps(dict(inputs=sha(target),design=sha(HERE/'design.md'),builder=sha(__file__),
        library=sha(HERE.parent/'rate_mixture_roots_20261121/panel.py'),seed=cfg['seeds'],families=120,
        tips=sum(len(r['mapping']) for r in rows),codon_columns_across_tips=300*sum(len(r['mapping']) for r in rows)),indent=2)+'\n')
if __name__=='__main__':main()
