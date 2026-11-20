"""End-to-end normal ML search complement to the 660 matched fixed trees."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import tempfile
import time

import numpy as np
from bench import OLD, OUT, MODELS, digest, records, sha, write_inputs
from fair_compare import execute as run_process


def execute(task,exe):
    case,rep,index=task
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        write_inputs(case,d)
        args=['infer','--species-tree',d/'species','--gene-tree',d/'tree','--mapping',d/'map',
              '--alignment',d/'fa','--datatype','dna','--model','GTR','--parameter-mode','ml',
              '--reconciliation','DTLX','--x-rate','auto','--dtl-parameters',d/'rates','--root-evidence','joint',
              '--max-evaluations','500000']
        for model in MODELS[::(-1 if (rep+index)%2 else 1)]:
            r=dict(family=case['family'],condition=case['condition'],rep=rep,model=model)
            try:
                folder=d/model
                cmd=list(map(str,[exe,*args,'--root-model',model]))
                proc=run_process(cmd,folder,time.perf_counter()+180)
                r.update(cost=dict(wall=proc['wall_seconds'],cpu=proc.get('cpu_seconds'),rss=proc['process_peak_rss_bytes']),
                         status=proc['status'],exit_code=proc['exit_code'])
                if proc['status'] in ('success','partial'):
                    doc=json.loads((folder/'stdout.log').read_text())
                    r.update(search_count=doc['search']['evaluations'],
                             primary=digest([doc['outputs']['gene_tree_newick'],doc['scores']]))
            except Exception as error:
                r.update(status='failed',error=repr(error))
            rows.append(r)
    return rows


def select():
    receipt=json.loads((OUT/'input-receipt.json').read_text())
    assert [sha(OLD),sha(OUT/'general.jsonl.gz')]==[receipt['old'],receipt['new']]
    cells=defaultdict(list)
    for c in records(OLD)+records(OUT/'general.jsonl.gz'):cells[c['condition'],c['generator']].append(c)
    rng=random.Random(41308)
    panel=[]
    for k in sorted(cells):panel.extend(rng.sample(sorted(cells[k],key=lambda c:c['family']),10))
    assert len(panel)==120
    rng.shuffle(panel)
    return panel


def main():
    p=argparse.ArgumentParser()
    p.add_argument('binary',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    panel=select()
    warm=execute((panel[0],0,0),args.binary)
    if any(r['status']!='success' for r in warm):print(warm,flush=True)
    assert all(r['status']=='success' for r in warm)
    rows=[]
    output=args.out/'normal-search.jsonl.gz'
    with ThreadPoolExecutor(4) as pool,gzip.open(output.with_suffix('.pending'),'xt') as stream:
        for rep in range(2):
            jobs=[(c,rep,i) for i,c in enumerate(panel)]
            random.Random(7813+rep).shuffle(jobs)
            for pairs in pool.map(lambda task:execute(task,args.binary),jobs):
                for r in pairs:stream.write(json.dumps(r,separators=(',',':'))+'\n')
                rows.extend(pairs)
                if len(rows)%40==0:print(len(rows),dict(Counter(r['status'] for r in rows)),flush=True)
    output.with_suffix('.pending').rename(output)
    paired=defaultdict(list)
    for r in rows:paired[r['family']].append(r)
    assert len(paired)==120 and len(rows)==480
    matched=[g for g in paired.values() if len(g)==4 and all(r['status']=='success' for r in g)]
    finished=[g for g in paired.values() if len(g)==4 and all(r['status'] in ('success','partial') for r in g)]
    assert all(len({(r['primary'],r['search_count'],r['status']) for r in g})==1 for g in finished)
    costs={m:{k:[float(np.median([r['cost'][k] for r in g if r['model']==m])) for g in matched]
              for k in ('wall','cpu','rss')} for m in MODELS}
    ratios=np.array(costs['unrest']['wall'])/costs['circulation']['wall']
    ci=np.percentile(np.median(np.random.default_rng(839617).choice(ratios,(4000,len(ratios)),replace=True),axis=1),[2.5,97.5])
    summary=dict(binary=sha(args.binary),results=sha(output),panel=digest([c['family'] for c in panel]),driver=sha(Path(__file__)),
                 design=sha(Path(__file__).with_name('normal-search-design.md')),
                 statuses=dict(Counter(r['status'] for r in rows)),
                 statuses_by_model={m:dict(Counter(r['status'] for r in rows if r['model']==m)) for m in MODELS},
                 all_wall_medians={m:float(np.median([np.median([r['cost']['wall'] for r in g if r['model']==m])
                                         for g in paired.values()])) for m in MODELS},
                 matched_families=len(matched),primary_identical=len(matched),
                 median={m:{k:float(np.median(v)) for k,v in cost.items()} for m,cost in costs.items()},
                 median_paired_wall_ratio=float(np.median(ratios)),ci95=ci.tolist())
    (args.out/'normal-search-summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    main()
