"""Compare automatic and explicit joint rooting with native mixture T2 output."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import traceback

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'rate_mixture_roots_20261121'))
from panel import fit, invoke, records, sha, ROOT_MODELS, parse, summary
from compare import parameters
from fair_compare import host
sys.path.insert(0,str(HERE.parent/'natural_hgt_20261111'))
from report_pilot import score

OUT=HERE.parents[1]/'docs/validation/real-matched-cds-20261121'
def explore(binary,c,f,label,d):
    args=parameters(d,c,f)
    extra=[] if label=='auto' else ['--root-evidence','joint','--root-model',ROOT_MODELS[c['type']]]
    status,doc,cost=invoke(binary,[*args,*extra,'--event-support','dtx'],d,label)
    a=dict(status=status,cost=cost)
    if status!='success':
        a['detail']=doc if isinstance(doc,str) else doc.get('search')
        return a
    roots=doc['root_support']['roots']
    entries={summary(parse(r['gene_tree_newick']))[3]:r for r in roots}
    assert len(entries)==len(roots)==2*len(c['mapping'])-3
    maximum=max(r['weight'] for r in roots)
    assert abs(sum(r['weight'] for r in roots)-1)<1e-8
    ties=[s for s,r in entries.items() if r['weight']>=maximum*math.exp(-1e-8)]
    split=ties[0]
    field='log_sequence_'+ROOT_MODELS[c['type']].replace('.','_').replace('-','_')
    assert all((field in r)==(label=='joint') for r in roots)
    ev=doc['outputs']['observable_event_support']
    assert ev['status']=='ok' and (ev['draws_requested'],ev['threshold'],ev['seed'])==(256,.35,0),ev['status']
    calls=[x['feature'][1:] for x in ev['calls'] if x['feature'][0]=='T2']
    events=[dict(genes=b,donor=ds,recipient=rs) for _,b,ds,rs in calls]
    a.update(split=split,tied=len(ties),calls=calls,kind=doc['root_support']['kind'],
             event_root_method=ev['conditioning'],ll_gap=doc['scores']['log_sequence']-f['ll'])
    assert abs(a['ll_gap'])<1e-5
    if 'target_split' in c:
        ref=tuple(c['target_split'])
        a.update(agreement=ref==split,available=ref in entries,target_weight=entries.get(ref,{}).get('weight',0),
                 agrees_with_any_tie=ref in ties)
    if 'donor_species' in c:
        a['hgt']=score(dict(c,gene_species=c['mapping']),dict(status=status,method='aioi_DTLX',transfers=events))
    common=[doc['scores'],doc['reconciliation_state'],[(s,r['log_reconciliation']) for s,r in sorted(entries.items())]]
    a['common_sha']=hashlib.sha256(json.dumps(common,sort_keys=True).encode()).hexdigest()
    return a

def work(task):
    binary,c,order=task
    item={k:c[k] for k in ('family','condition','matched','type')}
    item.update(order=order,arms={})
    try:
        f=fit((binary,c))
        item['fit']=f
        if f['status']!='success':
            return item
        for arm in order:
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    item['arms'][arm]=explore(binary,c,f,arm,Path(tmp))
                except Exception:
                    item['arms'][arm]=dict(status='technical_error',detail=traceback.format_exc())
        if all(a['status']=='success' for a in item['arms'].values()):
            assert len({a['common_sha'] for a in item['arms'].values()})==1
    except Exception:
        item['error']=traceback.format_exc()
    return item

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path)
    binary=p.parse_args().binary.resolve()
    ip=OUT/'inputs.jsonl.gz';seal=json.loads((OUT/'input-seal.json').read_text())
    assert (seal['sha256'],seal['design'])==(sha(ip),sha(HERE/'design.md'))
    rng=random.Random(169951);rows=records(ip);rng.shuffle(rows)
    tasks=[]
    for c in rows:
        arms=['auto','joint'];rng.shuffle(arms)
        tasks.append((binary,c,arms))
    pending=OUT/'progress.jsonl.gz'
    with gzip.open(pending,'xt') as out,ThreadPoolExecutor(8) as pool:
        for i,future in enumerate(as_completed([pool.submit(work,t) for t in tasks]),1):
            item=future.result();out.write(json.dumps(item,separators=(',',':'))+'\n');out.flush()
            if 'error' in item or any(a['status']=='technical_error' for a in item['arms'].values()):
                print('TECHNICAL',item['family'],str(item.get('error') or item['arms'])[-1700:],flush=True)
            if i%25==0: print('Finished',i,'/',len(tasks),flush=True)
    result=OUT/'results.jsonl.gz';pending.rename(result)
    (OUT/'receipt.json').write_text(json.dumps(dict(binary=sha(binary),host=host(),inputs=sha(ip),
        results=sha(result),run=sha(__file__),workers=8),indent=2)+'\n')
