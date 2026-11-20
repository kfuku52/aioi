"""Post-search joint rooting on the *matched* reversible from-NJ SPR estimate."""
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from paired import OUT, PREV, inputs, parse, public_fit, summary


def inspect(row,case,binary):
    if row['V']['status'] not in ('success','partial'):
        return dict(family=row['family'],status=row['V']['status'])
    v=row['V']
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        paths=inputs(folder,case)
        doc,_=public_fit(binary,paths,folder,v['tree'],v,'roots')
    roots=doc['root_support']['roots']
    def score(r):return r['log_sequence_circulation']+r['log_reconciliation']
    roots=[r for r in roots if r['log_reconciliation'] is not None]
    peak=max(map(score,roots)); winners=[r for r in roots if score(r)>=peak-1e-8]
    truth=summary(parse(case['truth_root']))[3]
    splits=[summary(parse(r['gene_tree_newick']))[3] for r in winners]
    return dict(family=row['family'],status='success',ties=len(winners),
                root=sum(k==truth for k in splits)/len(splits),objective=peak)


if __name__=='__main__':
    binary=json.loads((OUT/'run.json').read_text())['paths'][0]
    with gzip.open(OUT/'families.jsonl.gz','rt') as f: rows=list(map(json.loads,f))
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f:cases={c['family']:c for c in map(json.loads,f)}
    with ThreadPoolExecutor(6) as pool: result=list(pool.map(lambda r:inspect(r,cases[r['family']],binary),rows))
    with gzip.open(OUT/'root-control.jsonl.gz','wt') as f:
        for r in result:f.write(json.dumps(r,separators=(',',':'))+'\n')
