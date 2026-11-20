import argparse,csv,gzip
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from common import *
from histories import records
from readout import comparison
from trees import parse,summary,leaf_sets

def edge_lengths(tree):
    nodes,root=parse(tree)
    all_leaves,clades=leaf_sets((nodes,root))
    sums=Counter()
    for i,n in enumerate(nodes):
        if i!=root:
            side=min(sorted(clades[i]),sorted(all_leaves-clades[i]))
            sums[tuple(side)]+=n['length']
    return sums

def main(exe):
    native={r['family']:r for r in lines(PRIOR/'native-default-families.jsonl.gz')}
    assert sha(PRIOR/'native-default-families.jsonl.gz')==read(PRIOR/'native-default.json')['rows_sha256']
    with gzip.open(BASE/'family-metrics.csv.gz','rt') as f:
        ids={r['family'] for r in csv.DictReader(f) if r['method']=='aioi_DTLX' and r['panel']=='main' and r['root']=='False' and float(r['rf'])==0}
    items=[(c,st) for c,st,_ in records('confirmation') if c['family'] in ids]
    assert len(items)==len(ids)==259
    def pair(item):
        c,st=item
        expected=summary(parse(c['true_tree']))
        observed=summary(parse(st['gene_tree']))
        assert expected[2]==observed[2] and expected[3]!=observed[3]
        row=dict(family=c['family'],generator=c['generator'],regime=c['regime'])
        with TemporaryDirectory() as td:
            for mode in ['fixed','oracle']:
                r,cost=probe(exe,Path(td),st,mode,true_tree=c['true_tree'])
                row[mode+'_status']=r['status']
                if r['status']=='zero_likelihood':
                    assert mode=='oracle';continue
                assert r['status']=='ok'
                if mode=='oracle':
                    assert summary(parse(r['gene_tree']))[1]==expected[1]
                    a,b=edge_lengths(st['gene_tree']),edge_lengths(r['gene_tree'])
                    assert set(a)==set(b) and max(abs(a[k]-b[k]) for k in a)<1e-8
                else: assert abs(r['ll']-st['log_reconciliation'])<1e-7
                row[mode]=triple(c['truth']['Lobs'],boundaries(r['fixed']))
                row[mode+'_cost']=cost
            assert row['fixed']==native[c['family']]['supported']
        return row
    with ThreadPoolExecutor(4) as pool:rows=list(pool.map(pair,items))
    save_rows(OUT/'oracle-families.jsonl.gz',rows)
    feasible=[r for r in rows if r['oracle_status']=='ok']
    stats=lambda rows:comparison([[r['fixed'],r.get('oracle',r['fixed'])] for r in rows],rows)
    all_pairs=stats(rows)
    result=dict(statuses=dict(Counter(r['oracle_status'] for r in rows)),whole=all_pairs,feasible=stats(feasible),
        pass_gate=bool(all_pairs['f1']['ci'][0]>0 and all_pairs['recall']['change']>0),
        input_fits=sha(PRIOR/'native-default-families.jsonl.gz'),probe=sha(exe),design=sha(HERE/'design.md'))
    write(OUT/'oracle.json',result)
    print(result['statuses'],result['whole']['baseline_counts'],result['whole']['candidate_counts'],result['pass_gate'],flush=True)
if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]))
