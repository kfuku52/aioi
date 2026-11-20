"""Paired native CLI timing on the sealed UNREST panel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'unrest_root_20261120'))
from compare import invoke, iqfit, parse, summary
from panel import OLD, OUT, records, sha

BASE_SHA='fbfd041485d73dfd3de3925e6ef989a48d2dd475958dedcf0f8afadf7549c973'
MODELS=('circulation','unrest')


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def write_inputs(case,d):
    for name,key in [('fa','fasta'),('tree','initial'),('species','species')]:
        (d/name).write_text(case[key])
    (d/'map').write_text('gene\tspecies\n'+''.join(f'{k}\t{v}\n' for k,v in sorted(case['mapping'].items())))
    (d/'rates').write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')


def fit(case,iq):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        write_inputs(case,d)
        ll,rates,pi,cost=iqfit(d,iq,case['initial'],'GTR+FO',117,180.)
        return dict(family=case['family'],pi=[x/sum(pi) for x in pi],rates=rates,ll=ll)


def measure(case,params,ref,binaries,rep,order):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        write_inputs(case,d)
        fmt=lambda v:','.join(format(x,'.17g') for x in v)
        common=['evaluate','--gene-tree',d/'tree','--species-tree',d/'species','--alignment',d/'fa','--mapping',d/'map',
                '--datatype','dna','--model','GTR','--parameter-mode','fixed','--frequencies',fmt(params['pi']),
                '--exchangeabilities',fmt(params['rates']),'--dtl-parameters',d/'rates','--reconciliation','DTLX',
                '--x-rate','fixed:.2','--origin','uniform','--ascertainment','at-least-one','--root-evidence','joint',
                '--support-draws','0','--event-support','off','--traceback-mode','off']
        rows=[]
        profiles={}
        for build,model in order:
            row=dict(family=case['family'],condition=case['condition'],rep=rep,build=build,model=model)
            try:
                row['cost']=invoke([binaries[build],*common,'--root-model',model],d)
                doc=json.loads((d/'out').read_text())
                assert doc['status']=='success' and abs(doc['scores']['log_sequence']-params['ll'])<1e-4
                support=doc['root_support']
                edge={summary(parse(r['gene_tree_newick']))[3]:r for r in support['roots']}
                assert len(edge)==len(support['roots'])==len(ref['edges'])
                scores=[]
                for prev in ref['edges']:
                    e=edge[tuple(prev['split'])]
                    assert e['log_reconciliation']==prev['rec']
                    score=e['log_sequence_'+model]
                    if model=='circulation':assert abs(score-prev['cycle'])<1e-6
                    else:assert abs(score-prev['unrest'])<.03
                    scores.append(score)
                if len(binaries)>1:
                    # Compare ties on log likelihoods, independently of exponentiation.
                    joint=[s+prev['rec'] if prev['rec'] is not None else float('-inf')
                           for s,prev in zip(scores,ref['edges'])]
                    def winners(values):
                        best=max(values)
                        return tuple(i for i,v in enumerate(values) if v>=best-1e-6)
                    profiles[build,model]=(scores,[edge[tuple(prev['split'])]['weight'] for prev in ref['edges']],
                                           winners(scores),winners(joint))
                    if model=='unrest':
                        row['fit_hash']=digest([(e['unrest_relative_rates'],e['unrest_projected_gradient']) for e in support['roots']])
                        row['forward_evaluations']=sum(e['unrest_evaluations'] for e in support['roots'])
                row.update(status='success',n=len(edge),root_report=digest(support),score_hash=digest(scores),
                           primary=digest([doc['scores'],doc['outputs']['gene_tree_newick']]))
            except Exception as error:
                row.update(status='timeout' if isinstance(error,TimeoutError) else 'failed',error=repr(error))
            rows.append(row)
        for row in rows:
            if row['build']!='after' or row['status']!='success':continue
            m=row['model']
            if ('before',m) not in profiles:continue
            a,b=profiles['before',m],profiles['after',m]
            row['max_score_delta']=max(abs(x-y) for x,y in zip(a[0],b[0],strict=True))
            row['max_weight_delta']=max(abs(x-y) for x,y in zip(a[1],b[1],strict=True))
            row['same_sequence_and_joint_winners']=a[2:]==b[2:]
        return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=('prepare','baseline','confirm'))
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--base-sha256',default=BASE_SHA,help='Expected pinned hash of a freshly rebuilt baseline')
    p.add_argument('--candidate',type=Path)
    p.add_argument('--iq',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((OUT/'input-receipt.json').read_text())
    inputs=[sha(OLD),sha(OUT/'general.jsonl.gz')]
    assert inputs==[receipt['old'],receipt['new']]
    refpath=OUT/'root-profiles.jsonl.gz'
    assert sha(refpath)==json.loads((OUT/'root-run.json').read_text())['results']
    cases=records(OLD)+records(OUT/'general.jsonl.gz')
    ref={r['family']:r for r in records(refpath)}
    assert len(cases)==len(ref)==len({c['family'] for c in cases})==660
    assert sha(args.base)==args.base_sha256
    params_path=args.out/'fixed-gtr.jsonl.gz'
    if args.phase=='prepare':
        assert sha(args.iq) in json.loads((OUT/'root-run.json').read_text())['binaries'].values()
        with ThreadPoolExecutor(4) as pool,gzip.open(params_path,'xt') as stream:
            for r in pool.map(lambda c:fit(c,args.iq),cases):
                stream.write(json.dumps(r)+'\n')
        return
    params={r['family']:r for r in records(params_path)}
    assert params.keys()==ref.keys()
    binaries={'before':args.base}
    reps=1
    if args.phase=='confirm':
        binaries['after']=args.candidate
        reps=3
    arms=[(b,m) for b in binaries for m in MODELS]
    # A balanced Latin square also balances first-order carryover over four rows.
    schedule=[(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)] if len(arms)==4 else [(0,1),(1,0)]
    def run(task):
        index,case,rep=task
        arm_order=[arms[i] for i in schedule[(index+rep)%len(arms)]]
        f=case['family']
        return measure(case,params[f],ref[f],binaries,rep,arm_order)
    assert all(r['status']=='success' for r in run((0,cases[0],0)))
    random.Random(76119).shuffle(cases)
    statuses=Counter()
    output=args.out/(args.phase+'.jsonl.gz')
    pending=output.with_suffix('.pending')
    with ThreadPoolExecutor(4) as pool,gzip.open(pending,'xt') as stream:
        for rep in range(reps):
            tasks=[(i,c,rep) for i,c in enumerate(cases)]
            random.Random(8951+rep).shuffle(tasks)
            for entries in pool.map(run,tasks):
                for r in entries:
                    statuses[r['status']]+=1
                    stream.write(json.dumps(r,separators=(',',':'))+'\n')
    pending.rename(output)
    metadata=dict(binaries={k:sha(v) for k,v in binaries.items()},inputs=inputs,gtr=sha(params_path),reference=sha(refpath),
                  design=sha(HERE/'design.md'),driver=sha(Path(__file__)),threads=1,workers=4,repetitions=reps,
                  inventory=statuses,results=sha(output),platform=platform.platform(),cpu=subprocess.getoutput('sysctl -n machdep.cpu.brand_string'))
    (args.out/(args.phase+'-receipt.json')).write_text(json.dumps(metadata,indent=2)+'\n')
    print(statuses,flush=True)
    assert statuses=={'success':660*reps*len(arms)}


if __name__=='__main__':
    main()
