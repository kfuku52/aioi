"""Analyse sealed coalescent-only genealogies with the same six ordinary searches."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import argparse
import gzip
import json
import random
import sys
import time

from run import HERE, METHODS, command, fair, summary, parse

def compute(args):
    d,folder,offset,protocol=args
    infile=lambda n: str(folder/n)
    n=d['sites']; paths=dict(species=infile('species.nwk'),initial=infile(f'n{n}.NJ.nwk'),alignment=infile(f'n{n}.fasta'),mapping=infile('mapping.tsv'))
    inp=dict(paths=paths,model='JC'); _,_,splits,_=summary(parse((folder/'truth.nwk').read_text()))
    with TemporaryDirectory(prefix='aioi-msc-') as tmp:
        p=Path(tmp); fc=p/'families.txt';fc.write_text(fair.families_text(inp,folder/'mapping.link'))
        rows=[]
        for i in range(6):
            m=METHODS[(i+offset)%6];native=m.startswith('aioi')
            dest=p/m;args=command(inp,m,protocol['engines']['aioi' if native else 'GeneRax'],protocol['cfg'],dest)
            if not native:args[args.index('--families')+1]=str(fc)
            v=fair.execute(args,dest,time.perf_counter()+15)
            row=dict(family=d['family'],species=d['species'],sites=n,method=m,**{k:w for k,w in v.items() if k!='folder'})
            if row['status']=='success' and not row['finished_before_deadline']: row['status']='late-output'
            if row['status']=='success':
                tree=(dest/('aioi.gene_tree.nwk' if native else 'generax/results/family/geneTree.newick')).read_text().strip()
                taxa,_,ss,_=summary(parse(tree));row.update(tree=tree,nrf=len(ss^splits)/(2*(len(taxa)-3)))
            rows.append(row)
        return rows

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('original',type=Path);a=p.parse_args(); base=a.original.resolve()
    out=HERE.parents[1]/'docs/validation/manuscript-length-20261119'
    protocol=fair.read(out/'protocol.json')
    for eng in protocol['engines'].values():assert fair.sha(eng['path'])==eng['executable_sha256']
    protocol['cfg'].update(aioi_total_cap=200000,aioi_max_rounds=100,budget_seconds=15)
    for rel,h in fair.read(base/'input-sha256.json').items(): assert fair.sha(base/rel)==h
    data=[r for r in fair.read(base/'datasets.json') if r['start']=='NJ']
    assert len(data)==240
    random.Random(20261119).shuffle(data)
    fair.dump(out/'msc-protocol.json',dict(source=fair.sha(base/'input-sha256.json'),methods=METHODS,inputs=240,cfg=protocol['cfg'],binary_hashes={k:v['executable_sha256'] for k,v in protocol['engines'].items()},selection='all 4/8 species, 100/500 sites, NJ; original coalescent histories; ordinary unrooted RF'))
    with ThreadPoolExecutor(max_workers=6) as pool,gzip.open(out/'msc-fits.jsonl.gz','xt') as f:
        for i,rs in enumerate(pool.map(compute,[(r,base/'data'/r['family'],j%6,protocol) for j,r in enumerate(data)]),1):
            for row in rs:f.write(json.dumps(row,separators=(',',':'))+'\n')
            if i%40==0:print(i,'/240',flush=True)
