"""Serialize each rooted topology in the same order before fixed-root Monte Carlo decoding."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from generate_panel import OUT
from confirm import inputs, key, measure, parse, sha, summary, triple


def canonical(newick):
    nodes, root = parse(newick)
    def visit(i):
        n=nodes[i]
        if n['children']:
            children=sorted(visit(j) for j in n['children'])
            shape='('+','.join(x[0] for x in children)+')'
            tree='('+','.join(x[1] for x in children)+')'
        else:
            shape=tree="'"+n['label'].replace("'","''")+"'"
        if i!=root: tree+=':'+format(n['length'],'.17g')
        return shape,tree
    return visit(root)[1]+';'


def decode(binary, case, row):
    out={'family':row['family'],'status':'missing'}
    if row['status']!='success':
        out['status']=row['status']
        return out
    try:
        with TemporaryDirectory(prefix='nni-fixed-calls-') as tmp:
            folder=Path(tmp)
            paths=inputs(folder,case)
            st=row['fitted']
            (folder/'rates').write_text(json.dumps({k:st[k] for k in ('duplication','transfer','loss')}))
            variants={}
            for arm in 'ABCR':
                tree=canonical(row[arm]['tree'])
                shape=summary(parse(tree))
                assert shape==summary(parse(row[arm]['tree'])) and tree==canonical(tree)
                (folder/'fit').write_text(tree)
                args=[str(binary),'evaluate','--gene-tree',str(folder/'fit'),'--species-tree',paths['species'],
                      '--alignment',paths['alignment'],'--mapping',paths['mapping'],'--model','JC','--datatype','dna',
                      '--reconciliation','DTLX','--parameter-mode','fixed','--x-rate','fixed:'+str(st['eta']),
                      '--dtl-parameters',str(folder/'rates'),'--origin',st['origin'],
                      '--ascertainment','at-least-one' if st['ascertainment'] else 'none',
                      '--event-support','dtx','--support-roots','fixed','--root-support','off']
                measure(args,folder/'out',folder/'err')
                doc=json.loads((folder/'out').read_text())
                ev=doc['outputs']['observable_event_support']
                assert doc['status']=='success' and ev['status']=='ok' and ev['threshold']==.35
                votes=sorted((key(c['feature'][1:]),c['votes']) for c in ev['calls'] if c['feature'][0]=='T2')
                ident=tuple(sorted(shape[1]))
                if ident in variants: assert variants[ident]==votes
                variants[ident]=votes
                out[arm]={'T2':triple(case['truth_T2'],[v[0] for v in votes]),'votes':votes}
        out['status']='success'
    except Exception as exc:
        out.update(status='timeout' if isinstance(exc,TimeoutError) else 'partial' if 'exit 6:' in str(exc) else 'failed',
                   error=repr(exc))
    return out


def raw(name):
    with gzip.open(OUT/name,'rt') as f:
        return list(map(json.loads,f))


def family_rows():
    """Attach decoded counts without changing the original evidence archive."""
    rows=raw('families.jsonl.gz')
    fixes={r['family']:r for r in raw('fixed-calls.jsonl.gz')}
    assert set(fixes)=={r['family'] for r in rows} and len(rows)==len(fixes)
    for r in rows:
        fixed=fixes[r['family']]
        if fixed['status']!='success': r['status']=fixed['status']
        else:
            for arm in 'ABCR': r[arm]['T2']=fixed[arm]['T2']
    return rows


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('binary',type=Path);args=ap.parse_args()
    manifest=json.loads((OUT/'run.json').read_text())
    assert sha(args.binary)==manifest['sha256'][args.binary.name]
    cases={r['family']:r for r in raw('inputs.jsonl.gz')}
    rows=raw('families.jsonl.gz')
    with ThreadPoolExecutor(6) as pool:
        result=list(pool.map(lambda r:decode(args.binary,cases[r['family']],r),rows))
    with gzip.open(OUT/'fixed-calls.jsonl.gz','xt') as f:
        for r in result: f.write(json.dumps(r,separators=(',',':'))+'\n')
    print(dict(Counter(r['status'] for r in result)),flush=True)
