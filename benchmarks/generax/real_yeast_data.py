"""Input-only acquisition, QC and prospective sealing of real yeast families."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import datetime
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import urllib.request

import dendropy
from trees import parse, summary

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'benchmarks/results/real-yeast-20261027-v1'
URL = 'https://wgd.statgen.ncsu.edu/Downloads/YeastWGD/'


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def dump(p, x): Path(p).write_text(json.dumps(x, indent=2, allow_nan=False)+'\n')
def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat()


def fasta(text):
    seq = {}; key = None
    for line in text.splitlines():
        if line.startswith('>'):
            key = line[1:].split()[0]
            if key in seq: raise ValueError('Duplicate FASTA identifier')
            seq[key] = ''
        elif line.strip():
            if key is None: raise ValueError('Sequence before header')
            seq[key] += line.strip().upper()
    return seq


def write_fasta(path, seq):
    path.write_text(''.join('>'+g+'\n'+s+'\n' for g,s in sorted(seq.items())))


def translate(seq):
    # Standard nuclear code, appropriate to these11 Saccharomycetaceae.
    bases = 'TCAG'
    aas = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'
    code = dict(zip(map(''.join,itertools.product(bases, repeat=3)), aas))
    if len(seq)%3: raise ValueError('CDS length not multiple of3')
    aa = ''.join(code.get(seq[i:i+3], 'X') for i in range(0,len(seq),3))
    if aa.endswith('*'): aa=aa[:-1]
    if '*' in aa: raise ValueError('Internal stop')
    return aa


def nj_aa(seq, seed):
    """Poisson-corrected pairwise AA NJ; gaps/missing excluded pairwise."""
    labels=sorted(seq);n=len(labels);adj={i:[] for i in range(n)};active=list(range(n));d={}
    for i in active:
        for j in active:
            pairs=[(a,b) for a,b in zip(seq[labels[i]],seq[labels[j]]) if a in 'ACDEFGHIKLMNPQRSTVWY' and b in 'ACDEFGHIKLMNPQRSTVWY']
            if not pairs: raise ValueError('No comparable residues')
            p=sum(a!=b for a,b in pairs)/len(pairs)
            d[i,j]=-math.log(max(1e-8,1-p)) if i!=j else 0.
    def connect(a,b,t):adj[a].append((b,t));adj[b].append((a,t))
    while len(active)>2:
        m=len(active);tot={i:sum(d[i,j] for j in active) for i in active}
        a,b=min(itertools.combinations(active,2),key=lambda ij:((m-2)*d[ij]-tot[ij[0]]-tot[ij[1]],ij))
        k=len(adj);adj[k]=[];length=.5*d[a,b]+(tot[a]-tot[b])/(2*(m-2))
        connect(a,k,max(1e-6,length));connect(b,k,max(1e-6,d[a,b]-length))
        others=[i for i in active if i not in (a,b)]
        for i in others:d[k,i]=d[i,k]=.5*(d[a,i]+d[b,i]-d[a,b])
        d[k,k]=0.;active=others+[k]
    connect(*active,max(1e-6,d[tuple(active)]))
    edges=[(a,b,t) for a in adj for b,t in adj[a] if a<b]
    a,b,t=random.Random(seed).choice(edges)
    def visit(u,parent,length):
        children=[visit(v,u,l) for v,l in adj[u] if v!=parent]
        return (labels[u] if u<n else '('+','.join(children)+')')+':'+format(length,'.17g')
    return '('+visit(a,b,t/2)+','+visit(b,a,t/2)+');\n'


def random_tree(labels, seed):
    rng=random.Random(seed);nodes=list(sorted(labels))
    while len(nodes)>1:
        a=nodes.pop(rng.randrange(len(nodes)));b=nodes.pop(rng.randrange(len(nodes)))
        nodes.append('('+a+':0.1,'+b+':0.1)')
    return nodes[0]+';\n'


def fetch(base):
    source=base/'sources';source.mkdir(parents=True,exist_ok=True)
    design=read(ROOT/'benchmarks/generax/real_yeast_20261027_design.json')
    for name in ('YeastWGD.tre','YeastWGD_bestorthos.txt','YeastWGD_orderdata.tar.gz'):
        if not (source/name).exists(): urllib.request.urlretrieve(URL+name,source/name)
    reg=base/'registration.json'
    if reg.exists(): raise FileExistsError('Preserve previous registration')
    dump(reg,dict(registered_at=stamp(),design=design,design_sha256=sha(ROOT/'benchmarks/generax/real_yeast_20261027_design.json'),
        source_url=URL,sources={p.name:sha(p) for p in source.glob('YeastWGD*') if p.is_file()},method_outputs_read=False))
    t=dendropy.Tree.get(path=str(source/'YeastWGD.tre'),schema='nexus',preserve_underscores=True)
    species=t.as_string(schema='newick',suppress_rooting=True,suppress_internal_node_labels=True,unquoted_underscores=True)
    assert len(summary(parse(species))[0])==11
    (base/'species.nwk').write_text(species)
    with (source/'YeastWGD_bestorthos.txt').open() as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
    strata={'single_copy':[],'multi_copy':[]}
    for r in rows:
        mapping={};tracks={}
        for key,g in r.items():
            if key not in ('SITE','BESTPROB') and g!='NONE':
                if g in mapping:raise ValueError('Gene occurs twice in reference')
                mapping[g]=key[:-1];tracks[g]=int(key[-1])
        group='multi_copy' if len(mapping)>11 else 'single_copy'
        strata[group].append(dict(pillar=int(r['SITE']),raw_reference_probability=float(r['BESTPROB']),mapping=mapping,tracks=tracks,stratum=group))
    candidates=[]
    for group,rr in strata.items():
        rr.sort(key=lambda r:hashlib.sha256((str(design['selection_seed'])+':'+str(r['pillar'])).encode()).hexdigest())
        for rank,r in enumerate(rr[:200]):candidates.append(dict(r,rank=rank))
    dump(base/'candidate-order.json',candidates)
    def one(r):
        path=source/('Pillar'+str(r['pillar'])+'_CDS.fas')
        if not path.exists():
            last=None
            for _ in range(3):
                try:
                    data=urllib.request.urlopen(URL+'Pillars/'+path.name,timeout=30).read();path.write_bytes(data);last=None;break
                except OSError as e:last=e
            if last:return dict(pillar=r['pillar'],status='download-error',error=str(last))
        try:
            seq=fasta(path.read_text());assert set(seq)==set(r['mapping'])
            aa={g:translate(s) for g,s in seq.items()}
            if any(not 80<=len(s)<=1200 or s.count('X')/len(s)>.01 for s in aa.values()):raise ValueError('Protein length/ambiguity QC')
            folder=base/'candidates'/str(r['pillar']);folder.mkdir(parents=True,exist_ok=False)
            rename={g:'g'+str(i).zfill(4) for i,g in enumerate(sorted(aa))}
            write_fasta(folder/'protein.fasta',{rename[g]:s for g,s in aa.items()})
            record=dict(r,source_sha256=sha(path),aliases={rename[g]:g for g in aa},
                mapping={rename[g]:r['mapping'][g] for g in aa},tracks={rename[g]:r['tracks'][g] for g in aa})
            dump(folder/'source.json',record)
            return dict(pillar=r['pillar'],status='protein-QC-pass',stratum=r['stratum'],rank=r['rank'])
        except (ValueError,AssertionError) as e:return dict(pillar=r['pillar'],status='input-QC-excluded',error=str(e))
    with ThreadPoolExecutor(4) as pool:records=list(pool.map(one,candidates))
    dump(base/'acquisition.json',dict(finished_at=stamp(),rows=records,statuses=dict(Counter(r['status'] for r in records))))
    tasks=sorted([r for r in records if r['status']=='protein-QC-pass'],key=lambda r:(r['stratum'],r['rank']))
    dump(base/'alignment-tasks.json',tasks)
    print(dict(acquired=len(records),alignment_tasks=len(tasks),statuses=dict(Counter(r['status'] for r in records))),flush=True)


def align(base,task,mafft):
    r=read(base/'alignment-tasks.json')[task-1];folder=base/'candidates'/str(r['pillar'])
    if hasattr(os,'sched_getaffinity'):
        allowed=sorted(os.sched_getaffinity(0));assert len(allowed)<=2;os.sched_setaffinity(0,{allowed[0]})
    args=[str(mafft),'--localpair','--maxiterate','1000','--thread','1',str(folder/'protein.fasta')]
    run=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=300)
    (folder/'mafft.log').write_text(run.stderr);dump(folder/'mafft-command.json',args)
    if run.returncode:raise ValueError('MAFFT failed')
    seq=fasta(run.stdout);assert len({len(s) for s in seq.values()})==1
    keep=[i for i in range(len(next(iter(seq.values())))) if sum(s[i]!='-' for s in seq.values())/len(seq)>=.5]
    seq={g:''.join(s[i] for i in keep) for g,s in seq.items()}
    sites=len(keep);good=100<=sites<=1800 and all(s.count('-')/sites<=.6 for s in seq.values())
    if good:write_fasta(folder/'alignment.fasta',seq)
    dump(folder/'alignment-QC.json',dict(status='pass' if good else 'excluded',sites=sites,kept_columns=keep,genes=len(seq),mafft_sha256=sha(mafft)))


def seal_inputs(base):
    registration=read(base/'registration.json');design=registration['design'];chosen=[];pilot=[];all_qc=[]
    tasks=read(base/'alignment-tasks.json')
    for group in design['strata']:
        eligible=[]
        for r in sorted((r for r in tasks if r['stratum']==group),key=lambda r:r['rank']):
            folder=base/'candidates'/str(r['pillar']);qc=read(folder/'alignment-QC.json');all_qc.append(dict(r,**qc))
            if qc['status']=='pass':eligible.append(r)
        assert len(eligible)>=102,(group,len(eligible))
        pilot+=eligible[:2];chosen+=eligible[2:102]
    records=[]
    for selected,phase in ((pilot,'pilot'),(chosen,'confirmation')):
        for r in selected:
            src=base/'candidates'/str(r['pillar']);meta=read(src/'source.json');seq=fasta((src/'alignment.fasta').read_text())
            folder=base/phase/('pillar'+str(r['pillar']));folder.mkdir(parents=True,exist_ok=False)
            (folder/'species.nwk').write_text((base/'species.nwk').read_text())
            (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(g+'\t'+s+'\n' for g,s in sorted(meta['mapping'].items())))
            dump(folder/'reference.json',meta);write_fasta(folder/'full.fasta',seq)
            rng=random.Random(design['cross_validation']['seed']+r['pillar']);indices=list(range(len(next(iter(seq.values())))));rng.shuffle(indices)
            masks=[sorted(indices[k::5]) for k in range(5)];dump(folder/'folds.json',masks)
            profiles={'full':seq,'alternative':seq}
            for k,mask in enumerate(masks):
                keep=[i for i in range(len(indices)) if i not in set(mask)]
                profiles['cv'+str(k)]={g:''.join(s[i] for i in keep) for g,s in seq.items()}
                write_fasta(folder/('test'+str(k)+'.fasta'),{g:''.join(s[i] for i in mask) for g,s in seq.items()})
            species=sorted(set(meta['mapping'].values()));drop=random.Random(design['robustness']['seed']+r['pillar']).choice(species)
            profiles['drop']={g:s for g,s in seq.items() if meta['mapping'][g]!=drop}
            t=dendropy.Tree.get(data=(base/'species.nwk').read_text(),schema='newick',preserve_underscores=True)
            t.prune_taxa_with_labels([drop]);(folder/'species-drop.nwk').write_text(t.as_string(schema='newick',suppress_rooting=True,unquoted_underscores=True))
            for profile,alignment in profiles.items():
                if profile!='full':write_fasta(folder/(profile+'.fasta'),alignment)
                mapping={g:meta['mapping'][g] for g in alignment}
                if profile=='drop':(folder/'mapping-drop.tsv').write_text('gene\tspecies\n'+''.join(g+'\t'+s+'\n' for g,s in sorted(mapping.items())))
                initial=random_tree(alignment,design['robustness']['initial_tree_seed']+r['pillar']) if profile=='alternative' else nj_aa(alignment,r['pillar'])
                assert summary(parse(initial))[0]==frozenset(alignment)
                (folder/(profile+'.initial.nwk')).write_text(initial)
            row=dict(family='pillar'+str(r['pillar']),pillar=r['pillar'],stratum=r['stratum'],phase=phase,
                genes=len(seq),species=11,sites=len(indices),dropped_species=drop,directory=str(folder.relative_to(base)))
            records.append(row)
    dump(base/'datasets.json',records);dump(base/'input-QC.json',all_qc)
    files=[p for phase in ('pilot','confirmation') for p in (base/phase).rglob('*') if p.is_file()]
    dump(base/'input-sha256.json',{str(p.relative_to(base)):sha(p) for p in files})
    dump(base/'selection.json',dict(finished_at=stamp(),registration_sha256=sha(base/'registration.json'),families=records,
        accuracy_read=False,pilot_families=4,confirmation_families=200,input_hashes=len(files),QC_counts=dict(Counter(r['status'] for r in all_qc))))
    print(dict(status='sealed',confirmation_families=200,pilot_families=4,QC_counts=dict(Counter(r['status'] for r in all_qc))),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['fetch','align','seal'])
    task_id=os.environ.get('SGE_TASK_ID','')
    p.add_argument('--directory',type=Path,default=DEFAULT);p.add_argument('--task',type=int,default=int(task_id) if task_id.isdigit() else None);p.add_argument('--mafft',type=Path)
    a=p.parse_args();base=a.directory.resolve()
    if a.phase=='fetch':fetch(base)
    elif a.phase=='align':
        if a.task is None:p.error('align requires an array task or --task')
        align(base,a.task,a.mafft.resolve())
    else:seal_inputs(base)
