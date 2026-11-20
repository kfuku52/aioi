"""Matched normal searches, fixed-root gate and per-family fixed-state checks."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import traceback

from inputs_study import HERE,ROOT,OUT
from confirm import evaluate,inputs,measure,triple,sha,host
from latest_six_refresh import METHODS,command
from event_accuracy import generax_events,native_events,key
from trees import parse,summary
import fair_compare as fair

CFG=dict(json.loads((ROOT/'docs/validation/native-event-support-20261120/protocol.json').read_text())['cfg'])
CFG.update(budget_seconds=120,aioi_total_cap=500000)
Q=OUT/'quartet.json'
BASE_SHA='5f3db08cd5e3249bd1433791e494e53fe676ba59fc35be84f997fe5167f5e5e4'

def supported(doc):
    data=doc['outputs']['observable_event_support']
    assert data['status']=='ok'
    return [key(c['feature'][1:]) for c in data['calls'] if c['feature'][0]=='T2']

def status(e):
    return 'timeout' if isinstance(e,TimeoutError) else 'partial' if 'exit 6:' in str(e) else 'failed'

def packet(doc):
    return dict(state=doc['reconciliation_state'],base=supported(doc),ll=doc['scores']['log_reconciliation'])

def addpulse(d,paths,scoring,data):
    arg=d/'pulse.json';arg.write_text(json.dumps(dict(paths=paths,**data)))
    cost=measure([sys.executable,'-S',str(HERE/'pulse.py'),str(scoring),str(arg)],d/'pulse-out',d/'pulse-err')
    return json.loads((d/'pulse-out').read_text()),cost

def gate(c,d,paths,args):
    fa=d/'rates';fa.write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
    gt=d/'G.nwk';gt.write_text(c['truth_root'])
    cmd=[str(args.aioi),'evaluate','--alignment',paths['alignment'],'--gene-tree',str(gt),'--species-tree',paths['species'],
         '--mapping',paths['mapping'],'--model','JC','--datatype','dna','--reconciliation','DTLX','--event-support','dtx',
         '--root-support','off','--support-roots','fixed','--parameter-mode','fixed','--dtl-parameters',str(fa),'--x-rate','fixed:.2']
    cost=measure(cmd,d/'json',d/'err');doc=json.loads((d/'json').read_text())
    data=packet(doc); pulse,extra=addpulse(d,paths,args.bin/'scaffolds',data)
    return dict(base=data['base'],candidate=pulse,baseline_cost=cost,additional_cost=extra)

def root_accuracy(doc,truth):
    roots=doc['root_support']['roots']
    best=max(r['weight'] for r in roots)
    eq=[r for r in roots if r['weight']>=best*math.exp(-1e-9)]
    return sum(summary(parse(r['gene_tree_newick']))[3]==truth for r in eq)/len(eq)

def search(c,index,d,paths,args,stage,include_pulse):
    methods=list(METHODS)+(['three'] if stage=='cycles' else [])
    methods=methods[index%len(methods):]+methods[:index%len(methods)]
    disease={}
    tree_summary=summary(parse(c['truth_root']))
    dataset=dict(paths=paths,model='JC')
    dtlx=None
    for arm in methods:
        row=disease[arm]={}
        try:
            folder=d/arm;folder.mkdir()
            native=arm.startswith('aioi') or arm=='three'
            exe=(args.bin/'aioi-three') if arm=='three' else args.aioi if native else args.generax
            method='aioi_DTLX' if arm=='three' else arm
            cmd=command(dataset,method,dict(path=str(exe)),CFG,folder)
            if method=='aioi_DTLX':
                cmd[cmd.index('--root-support')+1]='conditional'
                cmd+=['--event-support','dtx']
            if not native:
                link=folder/'links';link.write_text(''.join(f'{g} {s}\n' for g,s in sorted(c['mapping'].items())))
                (folder/'families.txt').write_text(fair.families_text(dataset,link))
            row['cost']=measure(cmd,folder/'stdout',folder/'stderr')
            if native:
                doc=json.loads((folder/'aioi.run.json').read_text())
                assert doc['status']=='success'
                pred=native_events(doc['outputs']['reconciliation_document'])
                tree=doc['outputs']['gene_tree_newick']
                row.update(evaluations=doc['search']['evaluations'],scores=doc['scores'],
                           representative_sha=fair.digest(doc['outputs']['reconciliation_document']))
                if method=='aioi_DTLX':
                    row.update(mixed=supported(doc),terminal=doc['terminal_nni'])
                    if arm=='aioi_DTLX':
                        dtlx=doc
            else:
                pre=folder/'generax/reconciliations/family'
                pred=generax_events(Path(str(pre)+'_reconciliated.xml'),Path(str(pre)+'_eventCounts.txt'))
                tree=(folder/'generax/results/family/geneTree.newick').read_text().strip()
            labels,_,splits,root=summary(parse(tree));assert labels==set(c['mapping'])
            row.update(tree=tree,pred=pred,rf=len(splits^tree_summary[2])/(2*(len(labels)-3)),
                       root=int(root==tree_summary[3]),status='success')
        except Exception as e:
            row.update(error=traceback.format_exc(limit=2),status=status(e))
    if include_pulse:
        pre=disease['aioi_DTLX']
        try:
            data=packet(dtlx)
            pos,extra=addpulse(d,paths,args.bin/'scaffolds',data)
            assert pre['evaluations']+29+pos['evaluations']<=500000
            cost=dict(wall=pre['cost']['wall']+extra['wall'],cpu=pre['cost']['cpu']+extra['cpu'],rss=max(pre['cost']['rss'],extra['rss']))
            if cost['wall']>120: raise TimeoutError()
            disease['pulse']=dict(status='success',pulse=pos,mixed=pos['calls'],extra=extra,cost=cost)
        except Exception as e:
            disease['pulse']=dict(status=status(e),error=traceback.format_exc(limit=2))
    fixed={}
    if stage=='cycles' and dtlx is not None:
        st=dtlx['reconciliation_state']
        (d/'rates').write_text(json.dumps({k:st[k] for k in ('duplication','transfer','loss')}))
        (d/'fit').write_text(st['gene_tree'])
        for arm,exe in ([('one',args.aioi),('three',args.bin/'aioi-three')][::1 if index%2 else -1]):
            try:
                doc,cost=evaluate(d,paths,exe,st,'joint')
                assert abs(doc['scores']['log_reconciliation']-dtlx['scores']['log_reconciliation'])<1e-7
                fixed[arm]=dict(status='success',root=root_accuracy(doc,tree_summary[3]),cost=cost)
            except Exception as e:
                fixed[arm]=dict(status=status(e),error=traceback.format_exc(limit=2))
    return dict(methods=disease,fixed=fixed)

def run(x,args,include):
    idx,c=x
    r={k:c[k] for k in ('family','generator','regime','condition','seed','truth_T2')}
    for k in ('near','population_size'):
        if k in c:r[k]=c[k]
    try:
        with TemporaryDirectory(prefix='two-tests-') as t:
            d=Path(t);paths=inputs(d,c)
            if args.stage=='gate':
                r.update(gate(c,d,paths,args))
            else:
                r.update(search(c,idx,d,paths,args,args.stage,include))
            r['status']='success'
    except Exception as e:
        r.update(status=status(e),error=traceback.format_exc(limit=3))
    return r

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('stage',choices=('gate','search','cycles'));ap.add_argument('--aioi',type=Path,required=True)
    ap.add_argument('--generax',type=Path,required=True);ap.add_argument('--bin',type=Path,required=True)
    ap.add_argument('--smoke',action='store_true');ap.add_argument('--workers',type=int,default=6)
    args=ap.parse_args()
    assert sha(args.aioi)==BASE_SHA and json.loads(Q.read_text())['status']=='pass'
    design=sha(HERE/'design.md');assert design=='4d31e25b4b722c1d81fb0d94600932be443f1fa130f0cd679eeee1243e7b2186'
    inputfile=OUT/(args.stage+'.jsonl.gz')
    cases=list(map(json.loads,gzip.open(inputfile,'rt')))
    assert len({x['family'] for x in cases})==len(cases)==(540 if args.stage=='cycles' else 324)
    include=False
    if args.stage=='search':
        decision=json.loads((OUT/'gate-decision.json').read_text())
        assert decision['evidence']==sha(OUT/'gate-results.jsonl.gz')
        include=decision['proceed']
    if args.smoke:
        for x in [(0,cases[0]),(1,cases[-1])]:
            r=run(x,args,include)
            failures=[v for v in [r,*r.get('methods',{}).values(),*r.get('fixed',{}).values()] if v['status']!='success']
            if failures: raise RuntimeError(str(failures)[:6000])
        print('smoke passed');return
    target=OUT/(args.stage+'-results.jsonl.gz')
    if target.exists(): raise FileExistsError(target)
    items=list(enumerate(cases));random.Random(202611202).shuffle(items)
    with ThreadPoolExecutor(args.workers) as pool,gzip.open(target.with_suffix('.pending'),'xt') as f:
        inventory=Counter()
        for i,r in enumerate(pool.map(lambda x:run(x,args,include),items),1):
            inventory[r['status']]+=1
            for k,v in r.get('methods',{}).items():inventory[k+'/'+v['status']]+=1
            f.write(json.dumps(r,separators=(',',':'),allow_nan=False)+'\n')
            if i%54==0: print(i,dict(inventory),flush=True)
    target.with_suffix('.pending').rename(target)
    receipt=dict(design=design,study=sha(Path(__file__)),inputs=sha(inputfile),results=sha(target),
                 binaries={str(x.name):dict(path=str(x),sha256=sha(x)) for x in [args.aioi,args.generax,args.bin/'scaffolds',args.bin/'aioi-three']},
                 workers=args.workers,status=inventory,host=host(),candidate_pulse=include)
    (OUT/(args.stage+'-receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':main()
