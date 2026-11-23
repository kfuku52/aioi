"""Reproduce native event calls and verify root-sampling metadata in the original paired fits."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
from run import HERE,OUT,ROOT_MODELS,sha,records,invoke,parameters

def one(task):
    binary,c,r=task
    checks=[]
    for arm in ('auto','joint'):
        orig=r['arms'].get(arm,{})
        if orig.get('status')!='success':
            continue
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            args=parameters(d,c,r['fit'])
            if arm=='joint':
                args+=['--root-evidence','joint','--root-model',ROOT_MODELS[c['type']]]
            status,doc,_=invoke(binary,[*args,'--event-support','dtx'],d,'check')
            assert status=='success'
            ev=doc['outputs']['observable_event_support']
            direction=ev.get('root_evidence')
            assert ev['conditioning']=='unrooted_tree_and_fitted_parameters_equal_root_prior'
            assert (ev['draws_requested'],ev['threshold'],ev['seed'])==(256,.35,0)
            assert direction==(f"joint_stationary_{ROOT_MODELS[c['type']]}_midpoint_feasible_roots" if arm=='joint' else None)
            assert [v['feature'][1:] for v in ev['calls'] if v['feature'][0]=='T2']==orig['calls']
            assert doc['root_support']['kind']==orig['kind']
            roots=doc['root_support']['roots']
            assert all(abs(x.get('event_sampling_weight',x['weight'])-x['weight'])<1e-12 for x in roots)
            checks.append((c['type'],arm,ev['conditioning'],direction or 'reconciliation'))
    return checks

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path)
    binary=p.parse_args().binary.resolve()
    receipt=json.loads((OUT/'receipt.json').read_text())
    ip=OUT/'inputs.jsonl.gz';rp=OUT/'results.jsonl.gz'
    assert (sha(binary),sha(ip),sha(rp))==(receipt['binary'],receipt['inputs'],receipt['results'])
    idx={(c['family'],c['type']):c for c in records(ip)}
    cases=records(rp)
    with ThreadPoolExecutor(8) as pool:
        groups=Counter(g for checks in pool.map(one,[(binary,idx[r['family'],r['type']],r) for r in cases]) for g in checks)
    assert sum(groups.values())==sum(a['status']=='success' for r in cases for a in r['arms'].values())
    (OUT/'event-check.json').write_text(json.dumps(dict(results=sha(rp),script=sha(__file__),
        reproduced_calls_and_checked_sampling_for=sum(groups.values()),
        groups=[dict(type=t,arm=a,conditioning=k,evidence=e,verified=n) for (t,a,k,e),n in sorted(groups.items())]),indent=2)+'\n')
