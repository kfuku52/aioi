"""Run blinded single-family searches in restartable, hash-bound blocks."""
import gzip
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from prepare import HERE, OUT, fair
from event_accuracy import native_events, generax_events
from latest_six_refresh import command, METHODS

def search(item, idx, protocol):
    with TemporaryDirectory(prefix='aioi-ind-') as temp:
        root=Path(temp)
        paths={k:str(root/n) for k,n in [('alignment','alignment.fa'),('species','species.nwk'),('initial','NJ.nwk'),('mapping','map.tsv')]}
        Path(paths['alignment']).write_text(item['fasta'])
        Path(paths['species']).write_text(item['species']+'\n')
        Path(paths['initial']).write_text(item['initial'])
        mapping=sorted(item['mapping'].items())
        Path(paths['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in mapping))
        links=root/'links'; links.write_text(''.join(f'{g} {s}\n' for g,s in mapping))
        case=dict(paths=paths,model='JC')
        family=root/'families.txt'; family.write_text(fair.families_text(case,links))
        rows=[]
        for j in range(6):
            m=METHODS[(j+idx)%6]; native=m.startswith('aioi'); dest=root/m
            args=command(case,m,protocol['engines']['aioi' if native else 'GeneRax'],protocol['cfg'],dest)
            if not native: args[args.index('--families')+1]=str(family)
            r=fair.execute(args,dest,time.perf_counter()+120)
            del r['folder']
            r.update(method=m,family=item['family'],order=j)
            if r['status']=='success' and not r['finished_before_deadline']:
                r['status']='late-output'
            if r['status']=='success':
                try:
                    if native:
                        doc=fair.read(dest/'aioi.run.json')
                        assert doc['software_version']==protocol['engine_version'] and doc['model']['reconciliation']==m.split('_')[1]
                        assert doc['runtime']['threads']==1 and doc['model']['substitution']=='JC'
                        events=native_events(doc['outputs']['reconciliation_document'])
                        tree=(dest/'aioi.gene_tree.nwk').read_text()
                        r.update(raw=doc,stop=doc['search']['stop_reason'],scores=doc['scores'])
                    else:
                        base=dest/'generax/reconciliations/family'
                        xml=Path(str(base)+'_reconciliated.xml'); counts=Path(str(base)+'_eventCounts.txt')
                        events=generax_events(xml,counts)
                        tree=(dest/'generax/results/family/geneTree.newick').read_text()
                        r['raw']={'xml':xml.read_text(),'counts':counts.read_text(),'stats':(dest/'generax/results/family/stats.txt').read_text()}
                    assert not events['T2'] or 'T' in m.split('_')[1]
                    assert not events['X'] or 'X' in m.split('_')[1]
                    r.update(tree=tree.strip(),pred=events)
                except (KeyError,ValueError,AssertionError,OSError,IndexError) as e:
                    r.update(status='output-error',error=repr(e))
            if r['status']!='success':
                r['log']=(dest/'stdout.log').read_text()[-1600:]+(dest/'stderr.log').read_text()[-1600:]
                for name in ('aioi.run.json','aioi.partial.json','aioi.gene_tree.nwk'):
                    if (dest/name).is_file():r[name]=(dest/name).read_text()
            rows.append(r)
        return rows

@contextmanager
def exclusive(path):
    import fcntl
    with path.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def main():
    p=fair.read(OUT/'protocol.json')
    assert p['input_sha256']==fair.sha(OUT/'inputs.jsonl.gz') and p['design_sha256']==fair.sha(HERE/'design.md')
    assert p['generator_sha256']==fair.sha(HERE/'prepare.py')
    for name,h in p['source_hashes'].items(): assert fair.sha(HERE.parent/'generax'/name)==h
    for e in p['engines'].values(): assert fair.engine(Path(e['path']))==e
    key=fair.digest({'protocol':fair.sha(OUT/'protocol.json'),'runner':fair.sha(Path(__file__)),'order_seed':2026111909})
    with gzip.open(OUT/'inputs.jsonl.gz','rt') as f: data=[json.loads(line) for line in f]
    random.Random(2026111909).shuffle(data)
    with exclusive(OUT/'execution.lock'),ThreadPoolExecutor(max_workers=8) as pool:
        for pos in range(0,len(data),40):
            block=data[pos:pos+40]
            expected={(d['family'],m) for d in block for m in METHODS}
            target=OUT/f'fits-{pos//40:02}.jsonl.gz'; receipt=target.with_suffix('.receipt.json')
            if target.exists() and receipt.exists():
                assert fair.read(receipt)==dict(key=key,digest=fair.sha(target),rows=len(expected))
                with gzip.open(target,'rt') as f: seen=[(r['family'],r['method']) for r in map(json.loads,f)]
                assert len(seen)==len(expected) and set(seen)==expected
                continue
            if target.exists() or receipt.exists(): raise RuntimeError('An incomplete block requires inspection')
            temp=OUT/'active-block.gz'; seen=set()
            with gzip.open(temp,'wt',compresslevel=3) as f:
                for rows in pool.map(lambda t:search(t[1],t[0],p),enumerate(block,start=pos)):
                    for r in rows:
                        pair=(r['family'],r['method'])
                        assert pair not in seen;seen.add(pair)
                        f.write(json.dumps(r,separators=(',',':'))+'\n')
            assert seen==expected
            os.replace(temp,target)
            fair.dump(receipt,dict(key=key,digest=fair.sha(target),rows=len(expected)))
            print(f'{pos+len(block)}/{len(data)} families',flush=True)
if __name__=='__main__':main()
