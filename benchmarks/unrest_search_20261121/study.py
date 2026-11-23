"""Paired topology searches; compressed per-family evidence, no external estimator."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys
import tempfile
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'native_root_speed_20261120'))
from search import select
from bench import digest, write_inputs, records, OLD, sha
from compare import direct_ll, midpoint_roots, parse, summary
from fair_compare import execute, host
from prepare import standard
from event_accuracy import key
ARMS=('ordinary','late','unrest','cycle')
PREV=ROOT/'docs/validation/native-root-speed-20261120'
OUT=ROOT/'docs/validation/unrest-search-20261121'
PARAMS=('duplication','transfer','loss','eta')


def canonical_tree(text):
    nodes, root=parse(text)
    def visit(i):
        n=nodes[i]
        label=n['label']
        tree='('+','.join(sorted(visit(k) for k in n['children']))+')' if n['children'] else "'"+label.replace("'","''")+"'"
        return tree if i==root else tree+':'+format(n['length'],'.17g')
    return visit(root)+';'


def endpoint(truth, tree):
    a,b=summary(parse(truth)),summary(parse(tree))
    assert a[0]==b[0] and len(a[2])==len(b[2])==len(a[0])-3
    return dict(rf=len(a[2]^b[2])/(2*len(a[2])),root=int(a[3]==b[3]))


def panel():
    cases=select()
    receipt=json.loads((PREV/'normal-search-summary.json').read_text())
    assert digest([c['family'] for c in cases])==receipt['panel']
    design=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    design['seeds']['master']=1423000000
    for c in cases:
        if 'truth_T2' not in c:
            original=standard(design,design['generators'].index(c['generator']),
                              design['regimes'].index(c['regime']),int(c['family'].split('-')[-1]))
            assert ('unrest-'+original['family'],original['seed'],original['true_tree'],original['species'],original['mapping'])==(
                c['family'],c['history_seed'],c['truth_root'],c['species'],c['mapping'])
            c['truth_T2']=original['truth']['T2']
    return cases


def call(exe,args,d,label,row,timed=True):
    prior=sum(v['wall'] for v in row['costs'].values()) if timed else 0
    folder=d/label
    proc=execute(list(map(str,[exe,*args])),folder,time.perf_counter()+180-prior)
    if timed:
        row['costs'][label]=dict(wall=proc['wall_seconds'],cpu=proc['cpu_seconds'],rss=proc['process_peak_rss_bytes'])
    if proc['status']=='timeout':raise TimeoutError(label)
    if proc['status']=='partial':row['status']='partial'
    if proc['status']=='failed':raise RuntimeError((folder/'stderr.log').read_text()[:1000])
    return (folder/'stdout.log').read_text()


def run_arm(case,arm,gtr,exe,probe):
    row=dict(arm=arm,status='success',costs={})
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            write_inputs(case,d)
            (d/'gtr').write_text(' '.join(map(str,gtr['pi']+gtr['rates'])))
            common=['--alignment',d/'fa','--species-tree',d/'species','--mapping',d/'map','--datatype','dna',
                    '--model','GTR','--reconciliation','DTLX','--dtl-parameters',d/'rates']
            n=len(case['mapping'])
            if arm=='ordinary':
                args=['infer','--gene-tree',d/'tree',*common,'--parameter-mode','ml','--x-rate','auto',
                      '--root-model','unrest','--root-evidence','joint','--max-evaluations','500000',
                      '--event-support','off','--support-draws','0','--traceback-mode','off']
                doc=json.loads(call(exe,args,d,'search',row))
                state=doc['reconciliation_state']
                rates=[state[k] for k in PARAMS]
                tree=state['gene_tree']
                raw_roots=doc['root_support']['roots']
                by_split=midpoint_roots(tree)
                assert len(raw_roots)==len(by_split)==2*n-3
                def total(r):return r['log_sequence_unrest']+r['log_reconciliation'] if r['log_reconciliation'] is not None else -float('inf')
                peak=max(map(total,raw_roots))
                best=next(r for r in raw_roots if total(r)>=peak-1e-8)
                tree=by_split[summary(parse(best['gene_tree_newick']))[3]]
                row.update(sequence=best['log_sequence_unrest'],reconciliation=best['log_reconciliation'],
                           evaluations=doc['search']['evaluations'],primary_tree=state['gene_tree'])
                gtr=dict(pi=doc['model']['frequencies'],rates=doc['model']['exchangeabilities'])
            else:
                args=[d/'tree',d/'fa',d/'species',d/'map',d/'gtr',arm]
                stats,tree=call(probe,args,d,'search',row).splitlines()
                fields=stats.split()
                assert len(fields)==15
                row.update(zip(('initial','search_joint','sequence','reconciliation'),map(float,fields[:4])))
                rates=list(map(float,fields[4:8]))
                row.update(zip(('sweeps','moves','proposals','evaluations','profiles','forwards','capped'),map(int,fields[8:])))
                assert row['search_joint']+1e-6>=row['initial'] and row['proposals']==row['sweeps']*2*(n-3)
                assert arm!='unrest' or row['profiles']>row['proposals']*(2*n-3)
                if row['capped']:row['status']='partial'
            row.update(tree=tree,rates=rates,**endpoint(case['truth_root'],tree))
            (d/'final').write_text(canonical_tree(tree))
            (d/'rates').write_text(json.dumps(dict(zip(PARAMS,rates[:3]))))
            args=['evaluate','--gene-tree',d/'final',*common,'--parameter-mode','fixed','--x-rate','fixed:'+str(rates[3]),
                  '--frequencies',','.join(map(str,gtr['pi'])),'--exchangeabilities',','.join(map(str,gtr['rates']))]
            doc=json.loads(call(exe,[*args,'--root-support','off','--support-roots','fixed','--event-support','dtx'],d,'decode',row))
            ev=doc['outputs']['observable_event_support']
            assert ev['draws_requested']==256 and ev['threshold']==.35 and ev['seed']==0 and ev['status']=='ok'
            row['calls']=[key(c['feature'][1:]) for c in ev['calls'] if c['feature'][0]=='T2']
            truth, called=Counter(case['truth_T2']),Counter(row['calls'])
            row['T2']=[sum((truth&called).values()),sum((called-truth).values()),sum((truth-called).values())]
            model='circulation' if arm=='cycle' else 'unrest'
            check=json.loads(call(exe,[*args,'--root-model',model,'--root-evidence','joint','--support-draws','0',
                                       '--event-support','off','--traceback-mode','off'],d,'verify',row,False))
            roots=check['root_support']['roots']
            split=summary(parse(tree))[3]
            by_edge={summary(parse(r['gene_tree_newick']))[3]:r for r in roots}
            assert len(roots)==len(by_edge)==2*n-3
            returned=by_edge[split]
            assert returned['returned_root']
            score='log_sequence_'+model
            row['rescore_gap']=max(r[score]+r['log_reconciliation'] for r in roots if r['log_reconciliation'] is not None)-(row['sequence']+row['reconciliation'])
            row['rescore_shift']=returned[score]-row['sequence']
            assert abs(returned['log_reconciliation']-row['reconciliation'])<1e-6
            assert abs(row['rescore_shift'])<1e-4 and abs(row['rescore_gap'])<1e-4, (row['rescore_shift'],row['rescore_gap'])
            if model=='unrest':
                lines=case['fasta'].splitlines()
                seq={h[1:]:s for h,s in zip(lines[::2],lines[1::2])}
                ll,_=direct_ll(tree,seq,returned['unrest_relative_rates'])
                row['direct_shift']=ll-returned[score]
                assert abs(row['direct_shift'])<1e-6
    except Exception as exc:
        row.update(status='timeout' if isinstance(exc,TimeoutError) else 'failed',error=traceback.format_exc(limit=3))
    return row


def main():
    p=argparse.ArgumentParser()
    p.add_argument('aioi',type=Path);p.add_argument('probe',type=Path);p.add_argument('--smoke',action='store_true')
    a=p.parse_args()
    cases=panel()
    params=PREV/'fixed-gtr.jsonl.gz'
    assert sha(params)==json.loads((PREV/'confirm-receipt.json').read_text())['gtr']
    gtr={r['family']:r for r in records(params)}
    warm=next(c for c in records(OLD) if c['family'] not in {f['family'] for f in cases})
    def run(item):
        i,case=item
        order=[(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)][i%4]
        out={k:case[k] for k in ('family','condition','generator','regime','truth_T2')}
        out.update(n=len(case['mapping']),nj=endpoint(case['truth_root'],case['initial']))
        out['arms']={ARMS[j]:run_arm(case,ARMS[j],gtr[case['family']],a.aioi,a.probe) for j in order}
        return out
    test=run((0,warm))
    print('Warm-up:',{k:(v['status'],v.get('error',''),v['costs']) for k,v in test['arms'].items()},flush=True)
    assert all(v['status'] in ('success','partial') for v in test['arms'].values())
    if a.smoke:return
    output=OUT/'families.jsonl.gz'
    jobs=list(enumerate(cases));random.Random(10739).shuffle(jobs)
    with ThreadPoolExecutor(4) as pool,gzip.open(output.with_suffix('.pending'),'xt') as stream:
        statuses=Counter()
        for i,row in enumerate(pool.map(run,jobs),1):
            statuses.update(v['status'] for v in row['arms'].values())
            stream.write(json.dumps(row,separators=(',',':'))+'\n')
            if i%10==0:stream.flush();print(i,dict(statuses),flush=True)
    output.with_suffix('.pending').rename(output)
    manifest=dict(host=host(),workers=4,panel=digest([c['family'] for c in cases]),design=sha(HERE/'design.md'),
                  driver=sha(Path(__file__)),source=sha(HERE/'search.cpp'),cli=sha(a.aioi),probe=sha(a.probe),
                  gtr=sha(params),input_receipt=sha(ROOT/'docs/validation/unrest-root-20261120/input-receipt.json'),
                  results=sha(output),statuses=dict(statuses))
    (OUT/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':main()
