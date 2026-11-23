"""Direct CLI sensitivity test of the already-enabled homogeneous DNA default."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import random
from pathlib import Path
from statistics import median
import tempfile

from run import OUT,HERE,records,sha,summary,parse,invoke,score,host
from panel import inputs,save

def one(task):
    binary,c,arm_order=task
    row=dict(family=c['family'],condition=c['condition'],arms={},order=arm_order)
    for arm in arm_order:
        with tempfile.TemporaryDirectory() as work:
            d=Path(work)
            args=inputs(d,c);args[args.index('--model')+1]='JC'
            args=['infer',*args,'--parameter-mode','ml','--x-rate','auto','--topology-moves','nni',
                  '--event-support','dtx','--max-evaluations','500000']
            if arm=='ordinary':
                args+=['--root-evidence','reconciliation','--terminal-nni','off']
            status,doc,cost=invoke(binary,args,d,'infer')
            a=row['arms'][arm]=dict(status=status,cost=cost)
            if status!='success':
                a['detail']=doc if isinstance(doc,str) else doc['search']['stop_reason']
                continue
            ev=doc['outputs']['observable_event_support'];a['terminal']=doc['terminal_nni']
            if ev['status']!='ok':
                a.update(status='support_unavailable',detail=ev.get('reason'))
                continue
            assert (ev['draws_requested'],ev['threshold'],ev['seed'])==(256,.35,0)
            assert ev['conditioning']=='unrooted_tree_and_fitted_parameters_equal_root_prior'
            a['split']=summary(parse(doc['outputs']['gene_tree_newick']))[3]
            a['calls']=[x['feature'][1:] for x in ev['calls'] if x['feature'][0]=='T2']
            if 'target_split' in c:a['agreement']=list(a['split'])==c['target_split']
            if 'donor_species' in c:
                called=[dict(genes=b,donor=ds,recipient=rs) for _,b,ds,rs in a['calls']]
                a['hgt']=score(dict(c,gene_species=c['mapping']),dict(method='aioi_DTLX',status=status,transfers=called))
    if all(a['status']=='success' for a in row['arms'].values()):
        row['ordinary_objective_difference']=(row['arms']['ordinary']['terminal']['ordinary_objective']
                                              -row['arms']['auto']['terminal']['ordinary_objective'])
    return row

def main():
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path)
    binary=p.parse_args().binary.resolve()
    receipt=json.loads((OUT/'receipt.json').read_text())
    ip=OUT/'inputs.jsonl.gz'; path=OUT/'constant-results.jsonl.gz'
    assert sha(binary)==receipt['binary'] and sha(ip)==receipt['inputs']
    rows=[c for c in records(ip) if c['type']=='dna']
    assert len(rows)==161
    rng=random.Random(259888);rng.shuffle(rows)
    tasks=[]
    for c in rows:
        arms=['ordinary','auto'];rng.shuffle(arms);tasks.append((binary,c,arms))
    with ThreadPoolExecutor(8) as pool:
        save(path,pool.map(one,tasks))
    result=records(path)
    data={}
    for k in ('yeast','grass_positive','grass_control'):
        cohort=[r for r in result if r['condition']==k]
        good=[r for r in cohort if all(a['status']=='success' for a in r['arms'].values())]
        s=data[k]=dict(planned=len(cohort),paired=len(good))
        for arm in ('ordinary','auto'):
            aa=[r['arms'][arm] for r in good]
            s[arm]=dict(statuses=dict(Counter(r['arms'][arm]['status'] for r in cohort)),
                        roots=sum(a.get('agreement',False) for a in aa),
                        recovered=sum(a.get('hgt')=='correct_direction' for a in aa),
                        false_positive=sum(a.get('hgt')=='false_positive' for a in aa),
                        terminal_applied=sum(a['terminal']['applied'] for a in aa),
                        wall=median(a['cost']['wall'] for a in aa) if aa else None)
        s['root_gains']=sum(r['arms']['auto'].get('agreement',False) and not r['arms']['ordinary'].get('agreement',False) for r in good)
        s['root_losses']=sum(r['arms']['ordinary'].get('agreement',False) and not r['arms']['auto'].get('agreement',False) for r in good)
    (OUT/'constant-summary.json').write_text(json.dumps(dict(design=sha(HERE/'constant-design.md'),binary=sha(binary),
        host=host(),run=sha(__file__),inputs=sha(ip),results=sha(path),cohorts=data),indent=2)+'\n')

if __name__=='__main__':main()
