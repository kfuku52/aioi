"""Contemporaneous six-arm check of the released source on its original regression panel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time
from run import HERE, METHODS, fair, parse, summary

V=HERE.parents[1]/'docs/validation'
OUT=V/'manuscript-length-20261119'
def one(job):
    i,d,p=job; result=[]
    labels,_,truth,_=summary(parse(Path(d['paths']['truth']).read_text()))
    with TemporaryDirectory() as tmp:
        root=Path(tmp);mp=root/'mapping.link';mp.write_text(d['mapping_link'])
        fc=root/'families.txt';fc.write_text(fair.families_text(d,mp))
        for j in range(6):
            m=METHODS[(i+j)%6]; dest=root/m; native=m.startswith('aioi')
            args=fair.command(d,m,Path(p['engines']['aioi' if native else 'GeneRax']['path']),p['config'],dest)
            if not native:args[args.index('--families')+1]=str(fc)
            r=fair.execute(args,dest,time.perf_counter()+60);r.pop('folder')
            if r['status']=='success' and not r['finished_before_deadline']:r['status']='late-output'
            if r['status']=='success':
                tree=(dest/('aioi.gene_tree.nwk' if native else 'generax/results/family/geneTree.newick')).read_text()
                taxa,_,ss,_=summary(parse(tree));assert labels==taxa
                r.update(nrf=len(ss^truth)/(2*(len(labels)-3)),tree=tree.strip())
            result.append(dict(id=d['id'],family=d['family'],method=m,**r))
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('native',type=Path);opt=ap.parse_args()
    source=V/'aioi-0.1.35-delivery-20261119/standing-protocol.json.gz'
    with gzip.open(source,'rt') as f:p=json.load(f)
    p['engines']['aioi']['path']=str(opt.native.resolve())
    ds=p['datasets']; assert len(ds)==112 and len({d['family'] for d in ds})==20
    hashes={d['id']:{k:fair.sha(v) for k,v in d['paths'].items()} for d in ds}
    fair.dump(OUT/'release-panel-protocol.json',dict(methods=METHODS,version='0.1.35-dev',source_protocol_sha256=fair.sha(source),binaries={k:fair.sha(v['path']) for k,v in p['engines'].items()},inputs=hashes,config=p['config'],estimator='average within each of 20 families, then across families'))
    random.Random(20261119).shuffle(ds)
    with ThreadPoolExecutor(max_workers=6) as pool,gzip.open(OUT/'release-panel.jsonl.gz','xt') as f:
        for rs in pool.map(one,[(i,d,p) for i,d in enumerate(ds)]):
            for r in rs:f.write(json.dumps(r,separators=(',',':'))+'\n')
