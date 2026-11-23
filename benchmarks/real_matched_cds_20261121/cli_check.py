"""Small paired run from the ordinary infer entry point with full alternating ML."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import random
import tempfile
from run import OUT,HERE,records,sha,invoke,summary,parse,ROOT_MODELS,score
from panel import inputs,save

def one(task):
    binary,c,order=task
    row={k:c[k] for k in ('family','type','condition')};row.update(order=order,arms={})
    for label in order:
        with tempfile.TemporaryDirectory() as work:
            d=Path(work)
            args=['infer',*inputs(d,c),'--event-support','dtx','--max-evaluations','500000']
            if label=='joint':args+=['--root-evidence','joint','--root-model',ROOT_MODELS[c['type']]]
            status,doc,cost=invoke(binary,args,d,'infer')
            a=row['arms'][label]=dict(status=status,cost=cost)
            if status!='success':
                a['detail']=doc if isinstance(doc,str) else doc['search']['stop_reason']
                continue
            a['primary']=doc['outputs']['gene_tree_newick'];a['scores']=doc['scores']
            ev=doc['outputs']['observable_event_support']
            if ev['status']!='ok':
                a.update(status='support_unavailable',detail=ev.get('reason'))
                continue
            assert (ev['draws_requested'],ev['seed'],ev['threshold'])==(256,0,.35)
            a['conditioning']=ev['conditioning'];a['event_root_evidence']=ev.get('root_evidence')
            assert a['conditioning']=='unrooted_tree_and_fitted_parameters_equal_root_prior'
            assert bool(a['event_root_evidence'])==(label=='joint')
            roots=doc['root_support']['roots']
            top=max(r['weight'] for r in roots)
            split=next(summary(parse(r['gene_tree_newick']))[3] for r in roots if r['weight']>=top*math.exp(-1e-8))
            a['top']=split;a['calls']=[x['feature'][1:] for x in ev['calls'] if x['feature'][0]=='T2']
            if 'target_split' in c:a['agreement']=list(split)==c['target_split']
            if 'donor_species' in c:
                calls=[dict(genes=b,donor=ds,recipient=rs) for _,b,ds,rs in a['calls']]
                a['hgt']=score(dict(c,gene_species=c['mapping']),dict(method='aioi_DTLX',status=status,transfers=calls))
    if all(a['status']=='success' for a in row['arms'].values()):
        for k in ('primary','scores'):
            assert row['arms']['joint'][k]==row['arms']['auto'][k]
    return row

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path)
    binary=p.parse_args().binary.resolve()
    receipt=json.loads((OUT/'receipt.json').read_text());ip=OUT/'inputs.jsonl.gz'
    assert sha(binary)==receipt['binary'] and sha(ip)==receipt['inputs']
    rows=records(ip);chosen=set()
    for k,n in [('yeast',4),('grass_control',2),('grass_positive',2)]:
        names={c['family'] for c in rows if c['matched'] and c['condition']==k}
        chosen.update(sorted(names,key=lambda s:hashlib.sha256(('real-cds-cli-20261121/'+s).encode()).digest())[:n])
    plan=[c for c in rows if c['family'] in chosen]
    assert len(plan)==24
    rng=random.Random(334529);rng.shuffle(plan)
    tasks=[]
    for c in plan:
        arms=['auto','joint'];rng.shuffle(arms);tasks.append((binary,c,arms))
    path=OUT/'cli-results.jsonl.gz'
    with ThreadPoolExecutor(8) as pool:save(path,pool.map(one,tasks))
    runs=records(path)
    (OUT/'cli-summary.json').write_text(json.dumps(dict(families=sorted(chosen),binary=sha(binary),inputs=sha(ip),
        design=sha(HERE/'cli-design.md'),results=sha(path),script=sha(__file__),
        paired={t:sum(r['type']==t and all(a['status']=='success' for a in r['arms'].values()) for r in runs)
                for t in ('dna','aa','codon')},
        statuses={arm:dict(Counter(r['arms'][arm]['status'] for r in runs)) for arm in ('auto','joint')}),indent=2)+'\n')
