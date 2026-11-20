import argparse,random,statistics
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import numpy as np
from common import *
from fit import METHODS
from event_accuracy import truth_events,native_events,generax_events
from readout import comparison,measures,indices
from trees import parse,summary

def one(exe,case,raw,index):
    method=raw['method'];name=case['family']
    row=dict(family=name,method=method,generator=case['generator'],regime=case['regime'],status=raw['status'])
    if row['status']!='success':return row
    row['search']=dict(wall=raw['wall_seconds'],cpu=raw['cpu_seconds'],rss=raw['process_peak_rss_bytes'])
    row['root_correct']=summary(parse(case['true_tree']))[3]==summary(parse(raw['tree']))[3]
    target=case['truth']['Lobs']
    row['rep']=triple(target,raw['pred']['Lobs'])
    for k in ('D','T2','X'):
        row[k]=triple(case['truth'][k],raw['pred'][k])
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        if not method.startswith('aioi'):
            x=folder/'r.xml';y=folder/'counts';x.write_text(raw['raw']['xml']);y.write_text(raw['raw']['counts'])
            assert generax_events(x,y)==raw['pred']
            return row
        doc=raw['raw'];state=doc['reconciliation_state']
        assert native_events(doc['outputs']['reconciliation_document'])==raw['pred']
        if method=='aioi_DTLX':assert doc['outputs']['observable_loss_support']['status']=='disabled'
        for mode in (['fixed','mixed'] if index%2==0 else ['mixed','fixed']):
            r,cost=probe(exe,folder,state,mode)
            if r['status']!='ok':
                row['status']=mode+'-'+r['status'];return row
            assert abs(r['ll']-state['log_reconciliation'])<1e-7
            report=r['fixed' if mode=='fixed' else 'report']
            row[mode]=triple(target,boundaries(report))
            row[mode+'_calls']=report['calls'];row[mode+'_cost']=cost
            if mode=='mixed':
                roots=r['root_allocations']
                assert len(roots)==2*len(case['mapping'])-3
                assert len(set(tuple(x['side']) for x in roots))==len(roots)
                assert abs(sum(x['weight'] for x in roots)-1)<1e-10 and sum(x['draws'] for x in roots)==256
                row['effective_roots']=1/sum(x['weight']**2 for x in roots)
                row['root_weights']=roots
    return row

def main(exe):
    assert read(OUT/'oracle.json')['pass_gate']
    protocol=read(OUT/'protocol.json')
    assert sha(OUT/'inputs.jsonl.gz')==protocol['input_sha256']
    cases={c['family']:c for c in lines(OUT/'inputs.jsonl.gz')}
    assert len(cases)==600
    for c in cases.values():assert truth_events(c['species'],c['history'],c['history']['blocks'])==c['truth']
    random.seed(2026112007);all_rows=[]
    for i in range(15):
        path=OUT/f'fits-{i:02}.jsonl.gz'; receipt=read(path.with_suffix('.receipt.json'))
        assert receipt['content']==sha(path) and receipt['inputs']==[sha(OUT/'protocol.json'),sha(HERE/'search.py'),sha(HERE.parent/'manuscript_confirmation_20261119/fit.py')]
        block=list(lines(path));random.shuffle(block)
        if i==0:
            warm=next(r for r in block if r['method']=='aioi_DTLX' and r['raw']['reconciliation_state']['loss']>0)
            assert one(exe,cases[warm['family']],warm,0)['status']=='success'
        def work(pair):
            j,r=pair
            try:return one(exe,cases[r['family']],r,j)
            except Exception as e:return dict(family=r['family'],method=r['method'],status='report-timeout' if isinstance(e,TimeoutError) else 'report-error',error=repr(e))
        with ThreadPoolExecutor(8) as pool:all_rows.extend(pool.map(work,enumerate(block)))
        print('scored',len(all_rows), flush=True)
    assert len(all_rows)==len({(r['family'],r['method']) for r in all_rows})==3600
    save_rows(OUT/'family-scores.jsonl.gz',all_rows)
    by={(r['family'],r['method']):r for r in all_rows}
    families=sorted(f for f in cases if all(by[f,m]['status']=='success' for m in METHODS))
    result=dict(n=len(families),families_planned=len(cases),rows=len(all_rows),probe_sha256=sha(exe),
                statuses={m:dict(Counter(r['status'] for r in all_rows if r['method']==m)) for m in METHODS},methods={})
    for m in METHODS:
        rows=[by[f,m] for f in families]
        o={};result['methods'][m]=o
        modes=['rep','fixed','mixed'] if m.startswith('aioi') else ['rep']
        for mode in modes:
            triples=np.array([r[mode] for r in rows]);tot=triples.sum(axis=0)
            point=measures(tot);bootstrap=measures(triples[indices(rows)].sum(axis=1))
            cost={}
            for metric in ['wall','cpu','rss']:
                base=np.array([r['search'][metric] for r in rows],dtype=float)
                if mode!='rep':
                    add=np.array([r[mode+'_cost'][metric] for r in rows])
                    total=np.maximum(base,add) if metric=='rss' else base+add
                    cost[metric+'_extra_stage_median']=float(np.median(add))/(2**20 if metric=='rss' else 1)
                else:total=base
                cost[metric+'_pipeline_median']=float(np.median(total))/(2**20 if metric=='rss' else 1)
            o[mode]=dict(counts=tot.tolist(),**point,f1_ci=np.quantile(bootstrap['f1'],[.025,.975]).tolist(),**cost)
        for kind in ['D','T2','X']:
            counts=np.sum([r[kind] for r in rows],axis=0)
            o[kind]=dict(counts=counts.tolist(),f1=float(measures(counts)['f1']) if counts.sum() else None)
        if m.startswith('aioi'):
            o['contrasts']={}
            for group,sel in [('all',rows),('correct_root',[r for r in rows if r['root_correct']]),('wrong_root',[r for r in rows if not r['root_correct']])]+[(g,[r for r in rows if r['generator']==g]) for g in sorted({r['generator'] for r in rows})]:
                o['contrasts'][group]=comparison([[r['fixed'],r['mixed']] for r in sel],sel)
            o['rep_to_fixed']=comparison([[r['rep'],r['fixed']] for r in rows],rows)
    result['dtlx_vs_dtl']={mode:comparison([[by[f,'aioi_DTL'][mode],by[f,'aioi_DTLX'][mode]] for f in families],[by[f,'aioi_DTLX'] for f in families]) for mode in ['rep','fixed','mixed']}
    primary=result['methods']['aioi_DTLX']['contrasts']['all']
    result['passes']=bool(primary['f1']['ci'][0]>0 and primary['precision']['change']>=0 and primary['recall']['change']>=0)
    write(OUT/'summary.json',result)
if __name__=='__main__':main(Path(sys.argv[1]))
