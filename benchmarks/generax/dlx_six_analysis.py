"""Post-timing six-method audit and family-clustered event accuracy statistics."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import math
import numpy as np
import jsonschema
import dendropy
from dendropy.calculate import treecompare
import fair_compare as f
from dlx_six_study import METHODS,command
from event_accuracy import KINDS,native_events,generax_events,Universe,score,finish,truth_events
from event_counts import CountInside,shape
from conditions_metrics import metrics
from trees import parse


def estimate(x,operation='mean'):
    x=np.asarray(x,dtype=float)
    if not len(x):return dict(value=None,ci95=None,families=0)
    rng=np.random.default_rng(20261025);rep=x[rng.integers(len(x),size=(5000,len(x)))]
    reducer=np.mean if operation=='mean' else np.median
    return dict(value=float(reducer(x)),ci95=np.quantile(reducer(rep,axis=1),[.025,.975]).tolist(),families=len(x))


def ratio_interval(numerator,denominator):
    a,b=np.array(numerator),np.array(denominator)
    if b.sum()==0:return dict(value=None,ci95=None,families=len(a))
    rng=np.random.default_rng(20261025);ix=rng.integers(len(a),size=(5000,len(a)))
    den=b[ix].sum(axis=1);valid=den>0;draws=a[ix].sum(axis=1)[valid]/den[valid]
    return dict(value=float(a.sum()/b.sum()),ci95=np.quantile(draws,[.025,.975]).tolist(),families=len(a),valid_bootstrap=int(sum(valid)))


def collect(base,stage):
    folder=base/stage;protocol=f.read(folder/'protocol.json');rows=f.read(folder/'results.json');data={d['id']:d for d in protocol['datasets']}
    reps=protocol['config']['repetitions'] if stage=='timed' else 1
    if len(rows)!=len(data)*6*reps or len({(r['dataset'],r['method'],r['repetition']) for r in rows})!=len(rows):raise ValueError('Incomplete six-method measurement matrix')
    warmups=[]
    if stage=='timed':
        for receipt in sorted((folder/'inputs').glob('*-r-1-*/receipt.json')):
            r=f.read(receipt)
            if not r['warmup'] or r['repetition']!=-1 or f.inventory(Path(r['measurement']['folder']))!=r['inventory']:raise ValueError('Warmup receipt differs')
            if f.digest(r['key'])!=r['key_sha256']:raise ValueError('Warmup identity differs')
            warmups.append(r)
        if len(warmups)!=len(data)*6*protocol['config']['warmups']:raise ValueError('Warmup matrix incomplete')
    for name,engine in protocol['engines'].items():
        if f.engine(Path(engine['path']))!=engine:raise ValueError('Measured engine changed')
    parsed=[];checks=Counter();schema=f.read(f.ROOT/'schemas/run.schema.json')
    for i,r in enumerate(rows):
        record=dict(dataset=r['dataset'],family=r['family'],method=r['method'],regime=r['regime'],sites=r['sites'],genes=r['genes'],
                    repetition=r['repetition'],status=r['measurement']['status'],wall=r['measurement']['wall_seconds'],
                    cpu=r['measurement'].get('cpu_seconds'),rss=r['measurement']['process_peak_rss_bytes'])
        runfolder=Path(r['measurement']['folder']);actual=f.inventory(runfolder)
        if actual!=r['inventory'] or f.digest(r['key'])!=r['key_sha256']:raise ValueError('Run inventory or execution identity changed')
        if r['key']['command']!=f.read(runfolder/'command.json'):raise ValueError('Recorded argv changed')
        checked=dict(data[r['dataset']],paths=dict(data[r['dataset']]['paths']))
        if stage=='fixed':checked['paths']['initial']=checked['paths']['truth']
        engine=protocol['engines'][r['method'].split('_')[0]]
        expected_command=command(checked,r['method'],Path(engine['path']),protocol['config'],runfolder,stage=='fixed')
        if r['method'].startswith('GeneRax'):
            expected_command[expected_command.index('--families')+1]=r['key']['command'][r['key']['command'].index('--families')+1]
        if expected_command!=r['key']['command'] or r['key']['engine']!=engine:raise ValueError('Actual method command differs from registered command')
        for name,digest in r['key'].get('generated_configs',{}).items():
            if f.sha(name)!=digest:raise ValueError('GeneRax generated input configuration changed')
        for name,digest in r['key']['inputs'].items():
            if f.sha(data[r['dataset']]['paths'][name])!=digest and not (stage=='fixed' and name=='initial' and f.sha(data[r['dataset']]['paths']['truth'])==digest):raise ValueError('Input changed')
        checks['run_inventories']+=1
        if record['status'] not in ('success','partial'):
            parsed.append(record);continue
        d=data[r['dataset']];source=Path(d['directory']);species=(source/'species.nwk').read_text()
        truth_document=f.read(source/'event-truth.json');history=f.read(source/'history.json')
        # Preserve the frozen raw truth. Correct the common observable projection
        # from its complete physical graph, as recorded before main accuracy.
        truth=truth_events(species,history,history['blocks'])
        if any(truth[k]!=truth_document['events'][k] for k in ('D','X')):raise ValueError('Unrelated raw truth signature changed')
        universe=Universe(species,shape((source/'latent-H.nwk').read_text()))
        record['full_truth']=truth_document['full_counts']
        if r['method'].startswith('aioi'):
            run=f.read(runfolder/'aioi.run.json');jsonschema.validate(run,schema)
            if run['model']['reconciliation']!=r['method'].split('_')[1] or run['runtime']['threads']!=1:raise ValueError('Native method/worker mismatch')
            if run['model']['parameter_mode']!='ml' or run['model']['substitution']!='JC' or run['model']['dtl_mode']!='undated':raise ValueError('Native inference model contract differs')
            if r['method'] in ('aioi_DL','aioi_DLX') and run['model']['dtl_parameters']['transfer']!=0:raise ValueError('Structural transfer zero released')
            if run['outputs']['reconciliation_document'] is None:raise ValueError('Timed native history missing')
            pred=native_events(run['outputs']['reconciliation_document']);tree=runfolder/'aioi.gene_tree.nwk'
            record.update(stop=run['search']['stop_reason'],eta=run['model']['eta'],evaluations=run['search']['evaluations'])
            # Count moments only once per input/method, outside all timed stages.
            if r['repetition']==0:
                state=run['reconciliation_state']
                k=CountInside(state['species_tree'],state['mapping'],{x:state[x] for x in ('duplication','transfer','loss')},state['detection'],state['origin'])
                expected=k.evaluate(shape(state['gene_tree']),state['eta'])
                if abs(expected['log_likelihood']-state['log_reconciliation'])>1e-7:raise ValueError('Independent moment likelihood differs')
                record['full_expected']=expected['expected'];checks['independent_native_scores']+=1
            checks['native_contracts']+=1
        else:
            if '--do-not-reconcile' in r['key']['command']:raise ValueError('GeneRax history removed from timing')
            log=(runfolder/'stdout.log').read_text()+(runfolder/'stderr.log').read_text()
            if 'compiled without MPI' not in log or 'GeneRax 2.1.3' not in log:raise ValueError('GeneRax process/version contract differs')
            prefix=runfolder/'generax/reconciliations/family'
            pred=generax_events(Path(str(prefix)+'_reconciliated.xml'),Path(str(prefix)+'_eventCounts.txt'));tree=runfolder/'generax/results/family/geneTree.newick'
            config=Path(r['key']['command'][r['key']['command'].index('--families')+1]).read_text()
            expected=dict(d,paths=dict(d['paths']))
            if stage=='fixed':expected['paths']['initial']=expected['paths']['truth']
            mapping_path=Path(r['key']['command'][r['key']['command'].index('--families')+1]).with_name('mapping.link')
            if config!=f.families_text(expected,mapping_path) or mapping_path.read_text()!=d['mapping_link']:raise ValueError('GeneRax inputs differ from native data')
            checks['GeneRax_XML_counts']+=1
        if r['method'] not in ('aioi_DLX','aioi_DTLX') and pred['X']:raise ValueError('Structural X zero released')
        if r['method'] in ('aioi_DL','aioi_DLX','GeneRax_DL') and pred['T']:raise ValueError('Structural transfer zero released')
        if stage=='fixed' and shape(tree.read_text())!=shape(Path(d['paths']['truth']).read_text()):raise ValueError('Fixed-G fit changed topology/root')
        record['events']={kind:score(truth[kind],pred[kind],universe,kind,d['genes']-1) for kind in KINDS}
        record['RF']=metrics(parse(Path(d['paths']['truth']).read_text()),parse(tree.read_text()))['unrooted_rf_normalized']
        if r['repetition']==0:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted')
            dt=dendropy.Tree.get(path=d['paths']['truth'],**kw);di=dendropy.Tree.get(path=str(tree),**kw)
            raw=metrics(parse(Path(d['paths']['truth']).read_text()),parse(tree.read_text()))['unrooted_rf']
            if treecompare.symmetric_difference(dt,di)!=raw:raise ValueError('Independent RF differs')
            checks['independent_RF']+=1
        mapping=dict(line.split() for line in (source/'mapping.tsv').read_text().splitlines()[1:])
        record['duplications']=[]
        for value in pred['D']:
            partition=json.loads(value)[0];a,b=[{mapping[g] for g in child} for child in partition]
            record['duplications'].append(dict(signature=partition,confidence=len(a&b)/len(a|b)))
        record['scientific_hash']=f.digest(dict(tree=shape(tree.read_text()),events=pred))
        parsed.append(record)
    # Verify deterministic outputs across successful repetitions, not just rates.
    hashes=defaultdict(set)
    for r in parsed:
        if 'scientific_hash' in r:hashes[r['dataset'],r['method']].add(r['scientific_hash'])
    nondeterministic=[list(k) for k,v in hashes.items() if len(v)>1]
    f.dump(folder/'parsed-results.json',parsed)
    audit=dict(status='passed',checks=dict(checks),rows=len(rows),inputs=len(data),repetitions=reps,
               warmup_statuses=dict(Counter(r['measurement']['status'] for r in warmups)),warmup_inventories=len(warmups),
               truth_projection='v2: D2, recipient-visible T, S1/T1 loss frontier; raw full graph and physical counts preserved',
               nondeterministic_successful_outputs=nondeterministic,statuses=dict(Counter(r['status'] for r in parsed)))
    f.dump(folder/'verification.json',audit)
    return parsed,audit


def aggregate(parsed):
    first={}
    for r in sorted(parsed,key=lambda x:x['repetition']):
        if r['status']=='success' and (r['dataset'],r['method']) not in first:first[r['dataset'],r['method']]=r
    cases={r['dataset'] for r in parsed}
    common={d for d in cases if all((d,m) in first for m in METHODS)}
    summary=dict(common_inputs=len(common),planned_inputs=len(cases),common_families=len({r['family'] for r in first.values() if r['dataset'] in common}),
                 methods={},comparisons={},strata={})
    for method in METHODS:
        allrows=[r for r in parsed if r['method']==method];accuracy=[r for (d,m),r in first.items() if d in common and m==method]
        timed=defaultdict(list)
        for r in allrows:timed[r['family']].append(r)
        table=dict(statuses={s:sum(r['status']==s for r in allrows) for s in ('success','partial','failed','timeout','late-output')},
                   available_inputs=sum(m==method for d,m in first),common_inputs=len(accuracy),
                   wall_all=estimate([np.mean([r['wall'] for r in rr]) for rr in timed.values()]),
                   CPU_all=estimate([np.mean([r['cpu'] for r in rr if r['cpu'] is not None]) for rr in timed.values() if any(r['cpu'] is not None for r in rr)]),
                   peak_RSS_MiB=estimate([np.mean([r['rss']/1048576 for r in rr if r['rss'] is not None]) for rr in timed.values() if any(r['rss'] is not None for r in rr)]),events={})
        grouped=defaultdict(list)
        for r in accuracy:grouped[r['family']].append(r)
        table['RF']=estimate([np.mean([r['RF'] for r in rr]) for rr in grouped.values()])
        table['observable_total']={}
        for name,func in [('mean',lambda r:sum(r['events'][k]['predicted_events'] for k in ('D','T','Lobs','X'))),
                          ('true_mean',lambda r:sum(r['events'][k]['true_events'] for k in ('D','T','Lobs','X'))),
                          ('MAE',lambda r:abs(sum(r['events'][k]['predicted_events']-r['events'][k]['true_events'] for k in ('D','T','Lobs','X'))))]:
            table['observable_total'][name]=estimate([np.mean([func(r) for r in rr]) for rr in grouped.values()])
        table['stops']=dict(Counter(r.get('stop','GeneRax convergence') for r in allrows if r['status']=='success'))
        table['full_counts']={}
        structural={'X'} if method not in ('aioi_DLX','aioi_DTLX') else set()
        if method in ('aioi_DL','aioi_DLX','GeneRax_DL'):structural.add('T')
        for kind in ('D','T','L','X','DTL','DTLX'):
            available=defaultdict(list)
            for r in accuracy:
                expectation=r.get('full_expected')
                if expectation is not None:value=sum(expectation[k] for k in kind)
                elif set(kind)<=structural:value=0.
                else:continue
                truth=sum(r['full_truth'][k] for k in kind)
                available[r['family']].append((value,truth))
            table['full_counts'][kind]=dict(available_inputs=sum(map(len,available.values())),
                estimand='full physical conditional expectation at fitted parameters' if method.startswith('aioi') else 'structural zero only; other physical counts unavailable',
                mean=estimate([np.mean([a for a,b in rr]) for rr in available.values()]),
                MAE=estimate([np.mean([abs(a-b) for a,b in rr]) for rr in available.values()]),
                bias=estimate([np.mean([a-b for a,b in rr]) for rr in available.values()]))
        for kind in KINDS:
            fs={family:{k:float(np.mean([r['events'][kind][k] for r in rr])) for k in ('TP','FP','FN','candidate_FP','candidate_TP','candidate_negative_sites','candidate_TN','candidate_sites','FP_outside_candidates','count_absolute_error','count_error','count_exact','FP_per100_gene_joins')} for family,rr in grouped.items()}
            counts={k:[v[k] for v in fs.values()] for k in next(iter(fs.values()),{})}
            e={k:estimate(v) for k,v in counts.items()}
            if fs:
                tp,fp,fn=map(np.array,(counts['TP'],counts['FP'],counts['FN']))
                e.update(precision=ratio_interval(tp,tp+fp),recall=ratio_interval(tp,tp+fn),F1=ratio_interval(2*tp,2*tp+fp+fn),
                         event_accuracy=ratio_interval(tp,tp+fp+fn),FDR=ratio_interval(fp,tp+fp),
                         candidate_FPR=ratio_interval(counts['candidate_FP'],counts['candidate_negative_sites']),
                         candidate_accuracy=ratio_interval(np.array(counts['candidate_TP'])+np.array(counts['candidate_TN']),counts['candidate_sites']))
            e['pooled_counts']={k:sum(r['events'][kind][k] for r in accuracy) for k in ('TP','FP','FN','true_events','predicted_events','candidate_sites','candidate_negative_sites','FP_outside_candidates')}
            e['positive_families']=dict(truth=sum(any(r['events'][kind]['true_events'] for r in rr) for rr in grouped.values()),
                                       predicted=sum(any(r['events'][kind]['predicted_events'] for r in rr) for rr in grouped.values()))
            table['events'][kind]=e
        summary['methods'][method]=table
    for candidate,baseline in [('aioi_DLX','aioi_DL'),('aioi_DTLX','aioi_DTL'),('aioi_DLX','aioi_DTLX'),('aioi_DL','GeneRax_DL'),('aioi_DTL','GeneRax_DTL')]:
        family=defaultdict(lambda:defaultdict(list))
        for d in common:
            a,b=first[d,candidate],first[d,baseline]
            for kind in KINDS:
                family[a['family']][kind+'_MAE_change'].append(a['events'][kind]['count_absolute_error']-b['events'][kind]['count_absolute_error'])
                family[a['family']][kind+'_FP_change'].append(a['events'][kind]['FP']-b['events'][kind]['FP'])
            if candidate in ('aioi_DLX','aioi_DTLX') and baseline in ('aioi_DL','aioi_DTL'):
                present={f.digest(x['signature']) for x in a['duplications']};ds=b['duplications']
                c=np.array([x['confidence'] for x in ds]);removed=np.array([f.digest(x['signature']) not in present for x in ds],dtype=float)
                selectivity=float(np.mean((removed-removed.mean())*(c.mean()-c))) if ds else 0.
                family[a['family']]['D_removal_low_confidence_selectivity'].append(selectivity)
                family[a['family']]['D_removed'].append(float(removed.sum()))
                family[a['family']]['D_added'].append(sum(f.digest(x['signature']) not in {f.digest(y['signature']) for y in ds} for x in a['duplications']))
        pairs=defaultdict(dict)
        for r in parsed:
            if r['status']=='success':pairs[r['dataset'],r['repetition']][r['method']]=r
        for rs in pairs.values():
            if candidate in rs and baseline in rs:
                a,b=rs[candidate],rs[baseline];family[a['family']]['log_wall_ratio'].append(math.log(a['wall']/b['wall']))
        result={k:estimate([np.mean(v[k]) for v in family.values() if v[k]]) for k in {k for v in family.values() for k in v}}
        r=result.get('log_wall_ratio')
        if r and r['value'] is not None:result['wall_ratio']=dict(value=math.exp(r['value']),ci95=[math.exp(x) for x in r['ci95']],families=r['families'])
        summary['comparisons'][candidate+' minus '+baseline]=result
    for regime in sorted({r['regime'] for r in parsed}):
        subset=[r for r in parsed if r['regime']==regime]
        # Event strata use first successes, with no model selection by accuracy.
        summary['strata'][regime]={m:{kind:dict(TP=sum(r['events'][kind]['TP'] for (d,mm),r in first.items() if mm==m and r['regime']==regime and d in common),
                                                   FP=sum(r['events'][kind]['FP'] for (d,mm),r in first.items() if mm==m and r['regime']==regime and d in common),
                                                   FN=sum(r['events'][kind]['FN'] for (d,mm),r in first.items() if mm==m and r['regime']==regime and d in common)) for kind in KINDS} for m in METHODS}
        for m in METHODS:
            rr=[r for (d,mm),r in first.items() if mm==m and r['regime']==regime and d in common]
            summary['strata'][regime][m]['RF']=float(np.mean([r['RF'] for r in rr])) if rr else None
    return summary


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--stage',choices=['timed','fixed'],default='timed');o=p.parse_args()
    parsed,audit=collect(o.directory.resolve(),o.stage);summary=aggregate(parsed);f.dump(o.directory/o.stage/'summary.json',summary)
    print(json.dumps(dict(audit=audit,common_inputs=summary['common_inputs'],common_families=summary['common_families'])))


if __name__=='__main__':main()
