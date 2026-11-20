from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import random
from tempfile import TemporaryDirectory
from compare import OUT, HERE, ROOT, Path, engine, host, measure, json, command, lines, sys
from histories import sha

def timed(item):
    i,case=item
    with TemporaryDirectory(prefix='aioi-nr-wall-') as tmp:
        folder=Path(tmp)
        paths={k:str(folder/k) for k in ('initial','species','alignment','mapping')}
        for k in ('species','initial'):
            Path(paths[k]).write_text(case[k])
        Path(paths['alignment']).write_text(case['fasta'])
        Path(paths['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(case['mapping'].items())))
        sig=None
        result=dict(family=case['family'], condition=case['condition'], status='success', reconciliation=[],joint=[])
        order=('joint','reconciliation','reconciliation','joint') if i%2 else ('reconciliation','joint','joint','reconciliation')
        try:
            for idx,arm in enumerate(order):
                dest=folder/str(idx);dest.mkdir()
                args=command(dict(paths=paths,model='JC'),'aioi_DTLX',dict(path=str(binary)),cfg,dest)
                args[args.index('--root-support')+1]='conditional'
                args+=['--event-support','dtx','--root-evidence',arm]
                cost=measure(args,dest/'out',dest/'err')
                row=json.loads((dest/'aioi.run.json').read_text())
                if row['status']!='success':
                    result['status']=row['status'];break
                identity=[row['scores'],row['outputs']['gene_tree_newick'],row['reconciliation_state'],row['search']['evaluations']]
                if sig is None: sig=identity
                assert sig==identity
                result[arm].append(cost)
        except (AssertionError,TimeoutError,RuntimeError) as e:
            result.update(status='timeout' if isinstance(e,TimeoutError) else ('partial' if 'exit 6:' in str(e) else 'failed'),error=repr(e))
        return result
if __name__=='__main__':
    binary=Path(sys.argv[1]).resolve()
    seen=set();cases=[]
    for c in lines(OUT/'inputs.jsonl.gz'):
        cell=(c['regime'],c['generator'],c['condition'])
        if cell not in seen:
            seen.add(cell);cases.append(c)
    assert len(cases)==36
    cfg=json.loads((ROOT/'docs/validation/native-event-support-20261120/protocol.json').read_text())['cfg']
    random.Random(370102).shuffle(cases)
    assert timed((0,cases[0]))['status']=='success'
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(timed,enumerate(cases)))
    (OUT/'timing.json').write_text(json.dumps(dict(binary=engine(binary),host=host(),workers=4,rows=rows,
        statuses=dict(Counter(r['status'] for r in rows)),design_sha256=sha(HERE/'timing.md'),
        inputs_sha256=sha(OUT/'inputs.jsonl.gz')),indent=2)+'\n')
