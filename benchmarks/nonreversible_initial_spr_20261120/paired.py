"""From-NJ SPR and verified replay of the four terminal strategies."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import itertools
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'docs/validation/nonreversible-initial-spr-20261120'
PREV=ROOT/'docs/validation/nonreversible-nni-20261120'
sys.path.insert(0,str(HERE.parent/'nonreversible_nni_20261120'))
from normalize_calls import canonical, family_rows
from confirm import infer, inputs, key, measure, parse, sha, summary, triple, host

CFG=json.loads((PREV/'run.json').read_text())['cfg']
PARAMETERS=('duplication','transfer','loss','eta')
ARMS='ABRCVN'


def endpoint(tree, truth):
    pred=summary(parse(tree))
    assert pred[0]==truth[0] and len(pred[2])==len(truth[2])==len(truth[0])-3
    return dict(rf=len(pred[2]^truth[2])/(2*len(truth[2])),root=int(pred[3]==truth[3]))


def public_fit(binary,paths,d,tree,params,mode):
    (d/'checktree').write_text(canonical(tree))
    (d/'rates').write_text(json.dumps({k:params[k] for k in PARAMETERS[:3]}))
    args=[str(binary),'evaluate','--species-tree',paths['species'],'--alignment',paths['alignment'],
          '--mapping',paths['mapping'],'--gene-tree',str(d/'checktree'),'--model','JC','--datatype','dna',
          '--reconciliation','DTLX','--x-rate','fixed:'+str(params['eta']),
          '--parameter-mode','fixed','--dtl-parameters',str(d/'rates'),'--origin','uniform','--ascertainment','at-least-one']
    if mode=='events':
        args+=['--support-roots','fixed','--root-support','off','--event-support','dtx']
    else:
        args+=['--root-evidence','joint','--root-support','conditional','--event-support','off']
    cost=measure(args,d/'out',d/'err')
    doc=json.loads((d/'out').read_text())
    assert doc['status']=='success'
    return doc,cost


def joint(doc,arm,n):
    roots=doc['root_support']['roots']
    assert len(roots)==2*n-3
    def ll(r):
        return r['log_reconciliation']+(r['log_sequence_circulation'] if arm=='N' else doc['scores']['log_sequence'])
    return max(ll(r) for r in roots if r['log_reconciliation'] is not None)


def from_nj(arm,search,binary,paths,d,case,truth):
    command=[str(search)]+[paths[k] for k in ('initial','alignment','species','mapping')]+[arm]
    cost=measure(command,d/'out',d/'err')
    fields,tree=(d/'out').read_text().splitlines()
    values=fields.split()
    assert len(values)==15
    metrics=dict(zip(('initial','objective','sequence','reconciliation',*PARAMETERS),map(float,values[:8])))
    metrics.update(zip(('sweeps','moves','capped','seq_trials','root_trials','rate_trials','proposals'),map(int,values[8:])))
    assert metrics['seq_trials']>1 and metrics['proposals']>0 and metrics['objective']>=metrics['initial']-1e-7
    assert 1<=metrics['sweeps']<=3 and metrics['moves']<=metrics['sweeps']
    check,_=public_fit(binary,paths,d,tree,metrics,'roots')
    n=len(case['mapping'])
    assert abs(joint(check,arm,n)-metrics['objective'])<1e-6
    selected,=[r for r in check['root_support']['roots'] if r['returned_root']]
    assert abs(selected['log_reconciliation']-metrics['reconciliation'])<1e-6
    seq=selected['log_sequence_circulation'] if arm=='N' else check['scores']['log_sequence']
    assert abs(seq-metrics['sequence'])<1e-6
    fixed,decode=public_fit(binary,paths,d,tree,metrics,'events')
    ev=fixed['outputs']['observable_event_support']
    assert ev['status']=='ok' and ev['threshold']==.35 and ev['seed']==0 and ev['draws_requested']==256
    calls=[key(c['feature'][1:]) for c in ev['calls'] if c['feature'][0]=='T2']
    metrics.update(tree=tree,status='partial' if metrics['capped'] else 'success',cost=cost,decode=decode,
                   T2=triple(case['truth_T2'],calls),calls=calls,**endpoint(tree,truth))
    return metrics


def replay(i,case,prior,binary,terminal,paths,d):
    ordinary_dir=d/'ordinary'
    ordinary_dir.mkdir()
    fit,cost=infer(ordinary_dir,paths,binary,CFG)
    st=fit['reconciliation_state']
    assert st['gene_tree']==prior['A']['tree'] and all(st[k]==prior['fitted'][k] for k in prior['fitted'])
    out={}
    def old(arm,cost):
        return dict(status='success',cost=cost,**{k:prior[arm][k] for k in ('tree','rf','root','T2')})
    out['A']=old('A',cost)
    (d/'ordinary-tree').write_text(st['gene_tree'])
    cmd=[str(terminal),str(d/'ordinary-tree'),paths['alignment'],paths['species'],paths['mapping'],
         *[str(st[k]) for k in (*PARAMETERS,'origin')],str(int(st['ascertainment']))]
    for arm in list(itertools.permutations('BCR'))[i%6]:
        extra=measure(cmd+[arm],d/'out',d/'err')
        sc,tree=(d/'out').read_text().splitlines()
        assert tree==prior[arm]['tree'] and abs(float(sc.split()[1])-prior[arm]['objective'])<1e-8
        total={k:max(cost[k],extra[k]) if k=='rss' else cost[k]+extra[k] for k in cost}
        out[arm]=old(arm,total)
    return out


def study_case(item,binary,terminal,search,prior):
    i,c=item
    r={k:c[k] for k in ('family','condition','generator','regime')}
    truth=summary(parse(c['truth_root']))
    r.update(tips=len(truth[0]),true_T2=len(c['truth_T2']),nj=endpoint(c['initial'],truth))
    with TemporaryDirectory(prefix='initial-spr-') as tmp:
        d=Path(tmp);paths=inputs(d,c)
        for arm in list(itertools.permutations(('ordinary','V','N')))[i%6]:
            try:
                if arm=='ordinary':
                    r.update(replay(i,c,prior,binary,terminal,paths,d))
                else: r[arm]=from_nj(arm,search,binary,paths,d,c,truth)
            except Exception as exc:
                failure=dict(status='timeout' if isinstance(exc,TimeoutError) else 'failed',error=traceback.format_exc(limit=3))
                r.update({k:failure for k in ('ABRC' if arm=='ordinary' else arm)})
        if all(r[a]['status'] in ('success','partial') for a in 'VN'):
            initial,_=public_fit(binary,paths,d,c['initial'],dict(zip(PARAMETERS,(.1,.1,.2,.1))),'roots')
            for arm in 'VN':
                assert abs(r[arm]['initial']-joint(initial,arm,r['tips']))<1e-6
    return r


def load_panel(binary,terminal):
    verified=json.loads((PREV/'audit.json').read_text())['sha256']
    for f in ('inputs.jsonl.gz','families.jsonl.gz','fixed-calls.jsonl.gz','run.json'):
        assert sha(PREV/f)==verified[f]
    source=json.loads((PREV/'run.json').read_text())['sha256']
    assert sha(binary)==source['aioi'] and sha(terminal)==source['probe-v2']
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f: cases=list(map(json.loads,f))
    prior={r['family']:r for r in family_rows()}
    assert len(cases)==len(prior)==432 and prior.keys()=={c['family'] for c in cases}
    return cases,prior


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ('binary','terminal','search'): ap.add_argument(name,type=Path)
    ap.add_argument('--smoke',action='store_true')
    args=ap.parse_args()
    cases,prior=load_panel(args.binary,args.terminal)
    items=list(enumerate(cases));random.Random(16838).shuffle(items)
    def run(item):
        return study_case(item,args.binary,args.terminal,args.search,prior[item[1]['family']])
    if args.smoke:
        r=run(items[0])
        print({a:(r[a]['status'],r[a].get('error','')) for a in ARMS},flush=True)
        assert all(r[a]['status'] in ('success','partial') for a in ARMS)
        sys.exit()
    pending=OUT/'families.pending.jsonl.gz'
    statuses={a:Counter() for a in ARMS}
    with gzip.open(pending,'xt') as out,ThreadPoolExecutor(6) as pool:
        for i,r in enumerate(pool.map(run,items),1):
            out.write(json.dumps(r,separators=(',',':'))+'\n')
            for a in ARMS: statuses[a][r[a]['status']]+=1
            if i%36==0: print(i,statuses['N'],statuses['V'],statuses['A'],flush=True)
    pending.rename(OUT/'families.jsonl.gz')
    sources=[args.binary,args.terminal,args.search,HERE/'paired.py',HERE/'design.md',HERE/'search.cpp',
             PREV/'inputs.jsonl.gz',PREV/'audit.json',OUT/'families.jsonl.gz']
    (OUT/'run.json').write_text(json.dumps(dict(statuses=statuses,host=host(),workers=6,
        paths=list(map(str,[args.binary,args.terminal,args.search])),sha256={p.name:sha(p) for p in sources}),indent=2)+'\n')
