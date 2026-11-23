"""Reconstruct the archived inputs, then run a matched length series on macOS."""
import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'generax'))
from dtlx_generate import jc_sequences, newick
from event_accuracy import KINDS, generax_events, native_events
import fair_compare as fair
from latest_six_refresh import METHODS, command
from trees import nj_start, parse, summary

LENGTHS = [50, 100, 250, 500, 750, 1000]


def fasta(seq):
    return ''.join(f'>{k}\n{v}\n' for k,v in sorted(seq.items()))


def prepare(original, out):
    receipt = fair.read(original/'feasibility/protocol.json')
    engines = receipt['engines']
    for engine in engines.values():
        actual = fair.engine(Path(engine['path']))
        for key in ('executable_sha256','libraries'):
            assert actual[key] == engine[key], (engine['path'], key)
    confirm = original/'confirmation'
    manifest = fair.read(confirm/'input-sha256.json')
    for path, digest in manifest.items():
        assert fair.sha(confirm/path) == digest, path
    inputs = []
    for file in sorted((confirm/'families').glob('*/source.json')):
        record = fair.read(file)
        name = record['family']
        source = confirm/'data'/name
        tree = record['g']
        def scale(node):
            node['length'] *= 0.5
            for child in node['children']:
                scale(child)
        scale(tree)
        assert newick(tree) == (source/'moderate/G.nwk').read_text().strip()
        prefix = jc_sequences(tree,100,np.random.default_rng(record['seed']+701))
        suffix = jc_sequences(tree,900,np.random.default_rng(record['seed']+91000001))
        full = {k:v+suffix[k] for k,v in prefix.items()}
        for length in LENGTHS:
            seq = {k:v[:length] for k,v in full.items()}
            start = nj_start(seq,record['seed']+length)
            if length in (50,100):
                old = source/('challenging' if length == 50 else 'moderate')
                assert fasta(seq) == (old/'alignment.fasta').read_text()
                assert start == (old/'NJ.nwk').read_text()
            inputs.append(dict(family=name,length=length,regime=record['regime'],generator=record['generator'],
                        fasta=fasta(seq),initial=start,species=record['species_text'],mapping=record['mapping'],
                        true_tree=newick(tree),truth=fair.read(source/'moderate/event-truth.json')['events']))
    assert len(inputs)==720 and len({r['family'] for r in inputs})==120
    with gzip.open(out/'inputs.json.gz','wt') as f: json.dump(inputs,f,separators=(',',':'))
    protocol=dict(engines=engines,cfg=receipt['config'],design_sha256=fair.sha(HERE/'design.md'),
                  source_sha256=fair.sha(__file__),input_sha256=fair.sha(out/'inputs.json.gz'),
                  original_input_manifest_sha256=fair.sha(confirm/'input-sha256.json'),host=fair.host(),methods=METHODS)
    fair.dump(out/'protocol.json',protocol)


def task(args):
    item, offset, protocol = args
    name, length = item['family'], item['length']
    with TemporaryDirectory(prefix='aioi-ms-') as tmp:
        path=Path(tmp)
        files={'alignment':item['fasta'],'initial':item['initial'],'species':item['species']+'\n',
               'mapping':'gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(item['mapping'].items()))}
        paths={k:str(path/n) for k,n in zip(files,('alignment.fasta','NJ.nwk','species.nwk','mapping.tsv'))}
        for k, v in files.items(): Path(paths[k]).write_text(v)
        d=dict(paths=paths,model='JC')
        mapping=path/'mapping.link'
        mapping.write_text(''.join(f'{g} {s}\n' for g,s in sorted(item['mapping'].items())))
        fc=path/'families.txt'
        fc.write_text(fair.families_text(d,mapping))
        labels, rooted, splits, root_edge=summary(parse(item['true_tree']))
        out=[]
        for i in range(len(METHODS)):
            method=METHODS[(offset+i)%len(METHODS)]
            native=method.startswith('aioi')
            folder=path/method
            engine=protocol['engines']['aioi' if native else 'GeneRax']
            args=command(d,method,engine,protocol['cfg'],folder)
            if not native: args[args.index('--families')+1]=str(fc)
            measurement=fair.execute(args,folder,time.perf_counter()+120)
            row=dict(family=name,length=length,method=method,order=i,**{k:v for k,v in measurement.items() if k!='folder'})
            if row['status']=='success' and not row['finished_before_deadline']: row['status']='late-output'
            try:
                if row['status']=='success':
                    if native:
                        doc=fair.read(folder/'aioi.run.json')
                        assert doc['model']['reconciliation']==method.split('_')[1] and doc['model']['substitution']=='JC'
                        assert doc['software_version']=='0.1.24-dev' and doc['runtime']['threads']==1
                        tree=(folder/'aioi.gene_tree.nwk').read_text().strip()
                        pred=native_events(doc['outputs']['reconciliation_document'])
                        row.update(stop=doc['search']['stop_reason'],scores=doc['scores'])
                        raw={'run':doc}
                    else:
                        tree=(folder/'generax/results/family/geneTree.newick').read_text().strip()
                        prefix=folder/'generax/reconciliations/family'
                        xml=Path(str(prefix)+'_reconciliated.xml')
                        counts=Path(str(prefix)+'_eventCounts.txt')
                        pred=generax_events(xml,counts)
                        raw={'xml':xml.read_text(),'counts':counts.read_text(),'stats':(folder/'generax/results/family/stats.txt').read_text()}
                    taxa,clades,ss,rr=summary(parse(tree))
                    assert taxa==labels
                    row.update(tree=tree,nrf=len(splits^ss)/(2*(len(taxa)-3)),root_correct=root_edge==rr,
                               rooted=[sorted(x) for x in sorted(map(tuple,map(sorted,clades)))],unrooted=sorted(ss),events={},raw=raw)
                    for kind in KINDS:
                        a,b=Counter(item['truth'][kind]),Counter(pred[kind])
                        row['events'][kind]=[sum((a&b).values()),sum((b-a).values()),sum((a-b).values())]
                    if 'T' not in method.split('_')[1]: assert not pred['T2']
                    if 'X' not in method.split('_')[1]: assert not pred['X']
            except (AssertionError,OSError,ValueError,KeyError,IndexError) as ex:
                row.update(status='output-error',error=repr(ex))
            if row['status']!='success':
                row['log']=(folder/'stdout.log').read_text()[-1200:]+(folder/'stderr.log').read_text()[:1200]
            out.append(row)
        return out


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','run'])
    parser.add_argument('original',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if args.action=='prepare':
        if (args.out/'protocol.json').exists(): raise FileExistsError('Frozen protocol exists')
        prepare(args.original,args.out)
        return
    protocol=fair.read(args.out/'protocol.json')
    assert protocol['source_sha256']==fair.sha(__file__) and protocol['input_sha256']==fair.sha(args.out/'inputs.json.gz')
    with gzip.open(args.out/'inputs.json.gz','rt') as f: inputs=json.load(f)
    rng=random.Random(20261119)
    rng.shuffle(inputs)
    jobs=[(r,i%6,protocol) for i,r in enumerate(inputs)]
    with ThreadPoolExecutor(max_workers=8) as pool, gzip.open(args.out/'results.jsonl.gz','xt',compresslevel=4) as f:
        for i,rows in enumerate(pool.map(task,jobs),1):
            for row in rows: f.write(json.dumps(row,separators=(',',':'))+'\n')
            if i%10==0 or i==1:
                f.flush()
                print(i,'/720', {r['method']:r['status'] for r in rows},flush=True)


if __name__=='__main__': main()
