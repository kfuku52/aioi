"""Seal the actual sequence views and independent annotations before inference."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'rate_mixture_roots_20261121'))
# The simulation helper imports another module called prepare.
from panel import CODE, nj_start, sha, save

OUT = ROOT / 'docs/validation/real-matched-cds-20261121'
def fasta(s):
    result = {}
    for part in s.strip().split('>')[1:]:
        h, *lines = part.splitlines()
        key = h.split()[0]
        assert key not in result
        result[key] = ''.join(lines).upper()
    return result

def render(seqs):
    return ''.join(f'>{g}\n{s}\n' for g,s in sorted(seqs.items()))

def peptide(codon):
    return '-' if codon == '---' else CODE.get(codon, 'X')

def triplets(s):
    return [s[i:i+3] for i in range(0,len(s),3)]

def paired(c, dna):
    aa = {g: ''.join(map(peptide,triplets(s))) for g,s in dna.items()}
    assert set(aa)==set(c['mapping']) and len(set(map(len, aa.values())))==1
    assert all('*' not in s for s in aa.values())
    initial = nj_start(aa, 8842)
    c.update(initial=initial,matched=True)
    return [dict(c,type=t,fasta=render(aa if t=='aa' else dna)) for t in ('dna','aa','codon')]

def yeast(args):
    ref,base,mafft=args
    r=json.loads(ref.read_text())
    folder=ref.parent
    path=base/'sources'/f"Pillar{r['pillar']}_CDS.fas"
    assert sha(path)==r['source_sha256']
    raw=fasta(path.read_text())
    coding={}
    for g,orig in r['aliases'].items():
        s=raw[orig]
        assert len(s)%3==0 and '-' not in s
        codons=triplets(s)
        if peptide(codons[-1])=='*':
            codons.pop()
        assert all(peptide(x)!='*' for x in codons)
        coding[g]=codons
    proteins={g:''.join(map(peptide,q)) for g,q in coding.items()}
    assert proteins==fasta((base/'candidates'/str(r['pillar'])/'protein.fasta').read_text())
    run=subprocess.run([str(mafft),'--localpair','--maxiterate','1000','--thread','1','-'],
                       input=render(proteins),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       text=True,timeout=300,check=True)
    aligned=fasta(run.stdout)
    width=len(next(iter(aligned.values())))
    keep=[i for i in range(width) if 2*sum(s[i]!='-' for s in aligned.values())>=len(aligned)]
    dna={}
    for g,s in aligned.items():
        assert s.replace('-','')==proteins[g]
        it=iter(coding[g])
        columns=['---' if a=='-' else next(it) for a in s]
        assert next(it,None) is None
        dna[g]=''.join(columns[i] for i in keep)
        assert ''.join(map(peptide,triplets(dna[g])))==''.join(s[i] for i in keep)
    a,b=sorted(set(r['tracks'].values()))
    split=min(sorted(g for g in aligned if r['tracks'][g]==track) for track in (a,b))
    c=dict(family=folder.name,condition='yeast',mapping=r['mapping'],species=(folder/'species.nwk').read_text(),
           target_split=split,track_probability=r['raw_reference_probability'],source_sha=sha(path))
    return paired(c,dna)

def plants():
    out=[]
    for dataset,archive in [('grass','natural-hgt-20261111/pilot-inputs.zip'),
                            ('grass','natural-hgt-heldout-controls-20261112/inputs.zip'),
                            ('protein','distant-hgt-20261119/evaluation-set.zip')]:
        with zipfile.ZipFile(ROOT/'docs/validation'/archive) as z:
            prefix='grass/' if dataset=='grass' else ''
            manifest=json.loads(z.read(prefix+'manifest.json'))
            families=manifest['families'] if prefix else manifest
            for r in families:
                if dataset=='protein' and r['datatype']!='aa':
                    continue
                def content(name):
                    b=z.read(prefix+r['family']+'/'+name)
                    assert hashlib.sha256(b).hexdigest()==r['inputs'][name]
                    return b.decode()
                mapping=json.loads(content('mapping.json'))
                seqs=fasta(content('alignment.fasta'))
                assert seqs.keys()==mapping.keys()
                positive=bool(r['donor_species'])
                c=dict(family=r['family'],condition=dataset+('_positive' if positive else '_control'),
                       source=r['source'],mapping=mapping,species=content('species.nwk'),
                       donor_species=r['donor_species'],recipient_species=r['recipient_species'],
                       recipient_genes=r['recipient_genes'],source_sha=r['inputs']['alignment.fasta'])
                if dataset=='grass' and not positive:
                    group=sorted(g for g in mapping if mapping[g]=='Osat')
                    assert len(group)==1
                    c['target_split']=min(group,sorted(set(mapping)-set(group)))
                reasons=set()
                if dataset=='grass':
                    for s in seqs.values():
                        if len(s)%3: reasons.add('length')
                        if any('-' in x and x!='---' for x in triplets(s)): reasons.add('split_gap')
                        if any(peptide(x)=='*' for x in triplets(s)[:-1]): reasons.add('internal_stop')
                    if not reasons:
                        # Omit the last aligned codon for all sequences if it contains a terminal stop.
                        if any(peptide(s[-3:])=='*' for s in seqs.values()):
                            seqs={g:s[:-3] for g,s in seqs.items()}
                        out.extend(paired(c,seqs))
                        continue
                path=prefix+r['family']+'/initial.nwk'
                initial=z.read(path)
                if 'initial.nwk' in r['inputs']:
                    assert hashlib.sha256(initial).hexdigest()==r['inputs']['initial.nwk']
                out.append(dict(c,type=r['datatype'],initial=initial.decode(),matched=False,
                                qc=sorted(reasons),fasta=render(seqs)))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('yeast',type=Path);p.add_argument('mafft',type=Path)
    args=p.parse_args()
    paths=sorted(ref for ref in (args.yeast/'confirmation').glob('*/reference.json')
                 if json.loads(ref.read_text())['stratum']=='multi_copy')
    assert len(paths)==100
    rows=plants()
    with ThreadPoolExecutor(8) as pool:
        for group in pool.map(yeast,((f,args.yeast,args.mafft) for f in paths)):
            rows.extend(group)
    assert len({(c['family'],c['type']) for c in rows})==len(rows)
    outfile=OUT/'inputs.jsonl.gz'
    save(outfile,rows)
    (OUT/'input-seal.json').write_text(json.dumps(dict(sha256=sha(outfile),design=sha(HERE/'design.md'),
        preparation=sha(__file__),mafft=sha(args.mafft),rows=len(rows),families=len({c['family'] for c in rows})),indent=2)+'\n')
