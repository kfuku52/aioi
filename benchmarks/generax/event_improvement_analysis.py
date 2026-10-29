"""Post-execution inventory audit, calibration rule and held-out statistics."""
import argparse
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import numpy as np
import jsonschema
import fair_compare as f
from event_improvement_study import BASE,METHODS,command
from event_confidence_study import frozen,stamp
from event_accuracy import native_events,generax_events,Universe,score,truth_events
from event_counts import shape
from dlx_six_analysis import estimate,ratio_interval

KINDS=('D','T2','X')
STATUSES=('success','partial','failed','timeout','late-output','output-error','missing')


def collect(base,phase,*,engine_matches=None):
    folder=base/phase/'execution';protocol=f.read(folder/'protocol.json');rows=f.read(folder/'results.json')
    data={d['id']:d for d in protocol['datasets']};choices={v['name']:v for v in protocol['choices']}
    reps=protocol['design']['repetitions'] if phase=='confirmation' else 1
    expected={(d,m,r) for d in data for m in choices for r in range(reps)}
    if {(r['dataset'],r['method'],r['repetition']) for r in rows}!=expected or len(rows)!=len(expected):raise ValueError('Measurement matrix differs')
    f.datasets(protocol['config'])
    for engine in protocol['engines'].values():
        actual=f.engine(Path(engine['path']))
        if not (actual==engine if engine_matches is None else engine_matches(actual,engine)):raise ValueError('Measured engine changed')
    warmups=[]
    for receipt in (folder/'inputs').glob('*-r-1-*/receipt.json'):
        row=f.read(receipt)
        if row['inventory']!=f.inventory(Path(row['measurement']['folder'])) or f.digest(row['key'])!=row['key_sha256']:raise ValueError('Warmup receipt differs')
        warmups.append(row)
    if phase=='confirmation' and len(warmups)!=len(data)*len(choices)*protocol['design']['warmups']:raise ValueError('Missing warmups')
    parsed=[];checks=Counter();truth_cache={}
    for row in rows:
        d=data[row['dataset']];v=choices[row['method']];key=row['key'];runfolder=Path(row['measurement']['folder'])
        if f.inventory(runfolder)!=row['inventory'] or f.digest(key)!=row['key_sha256']:raise ValueError('Run inventory differs')
        expected_command=command(d,v,protocol['engines'][v['engine']],protocol['config'],runfolder,protocol['design'])
        if row['method'].startswith('GeneRax'):expected_command[expected_command.index('--families')+1]=key['command'][key['command'].index('--families')+1]
        if expected_command!=key['command'] or key['command']!=f.read(runfolder/'command.json'):raise ValueError('Actual argv differs')
        for name,digest in key['generated_configs'].items():
            if f.sha(name)!=digest:raise ValueError('Generated config changed')
        if key['engine']!=protocol['engines'][v['engine']] or key['inputs']!={k:f.sha(p) for k,p in d['paths'].items() if k!='truth'}:raise ValueError('Engine/input mismatch')
        checks['run_inventories']+=1;m=row['measurement']
        record={k:row[k] for k in ('dataset','family','regime','method','repetition')}
        record.update(status=m['status'],wall=m['wall_seconds'],cpu=m.get('cpu_seconds'),rss=m['process_peak_rss_bytes'])
        if m['status']!='success':parsed.append(record);continue
        try:
            if d['id'] not in truth_cache:
                source=Path(d['directory']);species=(source/'species.nwk').read_text();h=f.read(source/'history.json')
                truth=truth_events(species,h,h['blocks'])
                if truth!=f.read(source/'event-truth.json')['events']:raise ValueError('Frozen observable truth differs')
                truth_cache[d['id']]=(truth,Universe(species,shape((source/'latent-H.nwk').read_text())))
            truth,universe=truth_cache[d['id']]
            if v['model'].startswith('aioi'):
                doc=f.read(runfolder/'aioi.run.json');jsonschema.validate(doc,f.read(f.ROOT/'schemas/run.schema.json'))
                if doc['model']['reconciliation']!=v['model'].split('_')[1] or doc['runtime']['threads']!=1:raise ValueError('Native method mismatch')
                if doc['model']['x_penalty']!=v['penalty'] or doc['model']['parameter_mode']!='ml' or doc['model']['substitution']!='JC':raise ValueError('Native objective mismatch')
                if doc['model']['dtl_mode']!='undated' or doc['undated_branch_model']!='constant' or doc['model']['origin']['mode']!='uniform':raise ValueError('Native process differs')
                total=doc['search']['evaluations']+doc['search']['final_verification_evaluations']+(doc.get('parameter_diagnostics') or {}).get('diagnostic_evaluations',0)
                if total>protocol['config']['aioi_total_cap']:raise ValueError('Native primary evaluation allowance exceeded')
                if ('event_inference' in doc)!=(v['mode']!='off'):raise ValueError('Companion stage missing/unrequested')
                selected=doc.get('event_inference',{})
                history=selected.get('reconciliation_document',doc['outputs']['reconciliation_document'])
                pred=native_events(history)
                tree=shape(selected.get('gene_tree_newick',(runfolder/'aioi.gene_tree.nwk').read_text()))
                record.update(eta=selected.get('eta',doc['model']['eta']),primary_eta=doc['model']['eta'],stop=doc['search']['stop_reason'],
                              evaluations=doc['search']['evaluations'],auxiliary_root_evaluations=selected.get('root_likelihood_evaluations',0),
                              run_path=str(runfolder/'aioi.run.json'))
                if selected and selected['mode']!=v['mode']:raise ValueError('Decoder mode differs')
                if selected and selected['root_likelihood_evaluations']!=sum(selected[k] for k in ('objective_root_likelihood_evaluations','root_weight_likelihood_evaluations','sampler_likelihood_checks')):raise ValueError('Auxiliary evaluation ledger differs')
                if v['model']=='aioi_DL' and pred['T']:raise ValueError('Structural T zero released')
                if not v['model'].endswith('X') and pred['X']:raise ValueError('Structural X zero released')
                checks['native_contracts']+=1
            else:
                log=(runfolder/'stdout.log').read_text()+(runfolder/'stderr.log').read_text()
                if 'GeneRax 2.1.3' not in log or 'compiled without MPI' not in log:raise ValueError('GeneRax identity/worker mismatch')
                prefix=runfolder/'generax/reconciliations/family'
                pred=generax_events(Path(str(prefix)+'_reconciliated.xml'),Path(str(prefix)+'_eventCounts.txt'))
                tree=shape((runfolder/'generax/results/family/geneTree.newick').read_text())
                cfg=Path(key['command'][key['command'].index('--families')+1]);mapping=cfg.with_name('mapping.link')
                if cfg.read_text()!=f.families_text(d,mapping) or mapping.read_text()!=d['mapping_link']:raise ValueError('GeneRax input mismatch')
                checks['GeneRax_XML_counts']+=1
            record['events']={k:score(truth[k],pred[k],universe,k,d['genes']-1) for k in KINDS}
            mapping=dict(line.split() for line in Path(d['paths']['mapping']).read_text().splitlines()[1:])
            duplicates=[]
            for event in pred['D']:
                partition=json.loads(event)[0];a,b=[{mapping[g] for g in child} for child in partition]
                duplicates.append(dict(signature=partition,confidence=len(a&b)/len(a|b),correct=event in truth['D'],event=event))
            record.update(duplications=duplicates,scientific_hash=f.digest(dict(tree=tree,events=pred)))
        except (ValueError,KeyError,IndexError,OSError,AssertionError,jsonschema.ValidationError) as e:
            record.update(status='output-error',error=str(e));record.pop('events',None)
        parsed.append(record)
    hashes=defaultdict(set)
    for r in parsed:
        if 'scientific_hash' in r:hashes[r['dataset'],r['method']].add(r['scientific_hash'])
    nondeterminism=[list(k) for k,h in hashes.items() if len(h)>1]
    f.dump(folder/'parsed.json',parsed)
    audit=dict(status='passed',checks=dict(checks),planned_rows=len(expected),statuses=dict(Counter(r['status'] for r in parsed)),
               warmup_statuses=dict(Counter(r['measurement']['status'] for r in warmups)),warmup_rows=len(warmups),nondeterministic_successes=nondeterminism)
    f.dump(folder/'verification.json',audit)
    return parsed,protocol,audit


def pooled(rows,kind):
    counts={k:sum(r['events'][kind][k] for r in rows) for k in ('TP','FP','FN','true_events','predicted_events')}
    tp,fp,fn=[counts[k] for k in ('TP','FP','FN')]
    counts.update(F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,recall=tp/(tp+fn) if tp+fn else None,precision=tp/(tp+fp) if tp+fp else None)
    return counts


def select(base,parsed,protocol):
    path=base/'selection.json'
    if path.exists():raise FileExistsError('Preserve prospective selection')
    design=protocol['design'];rule=design['selection'];choices={v['name']:v for v in protocol['choices']}
    first={r['dataset']:r for r in parsed if r['method']=='aioi_DTLX_before' and r['status']=='success'}
    baseline={k:pooled(list(first.values()),k) for k in KINDS};tables=[]
    for name,v in choices.items():
        rr=[r for r in parsed if r['method']==name and r['status']=='success'];common=[r for r in rr if r['dataset'] in first]
        table=dict(variant=v,completion=len(rr)/len(protocol['datasets']),common_inputs=len(common),events={k:pooled(common,k) for k in KINDS})
        bb={k:pooled([first[r['dataset']] for r in common],k) for k in KINDS}
        violation=sum(max(0.,bb[k]['recall']-table['events'][k]['recall']-rule[k+'_recall_margin']) for k in ('D','X')) if common else 2.
        violation+=max(0.,rule['minimum_completion']-table['completion'])
        table.update(guard_violation=violation,qualified=violation<1e-12,eligible=v['mode'] in rule['eligible_modes'])
        tables.append(table)
    eligible=[t for t in tables if t['eligible']]
    if not any(t['common_inputs'] for t in eligible):raise ValueError('No candidate has a valid native output; inspect collector/audit before selection')
    def ordering(t):
        e=t['events'];v=t['variant']
        return (t['guard_violation'],-(e['T2']['F1'] or 0.),-(e['X']['recall'] or 0.),-(e['D']['recall'] or 0.),v['penalty'],v['mode']!='conditional')
    chosen=min(eligible,key=ordering)
    frozen(path,dict(frozen_at=stamp(),selected=chosen['variant'],qualified_on_calibration=chosen['qualified'],
                    baseline=baseline,candidates=tables,rule=rule,engines=protocol['engines'],
                    calibration_inventory_sha256=f.sha(base/'calibration/execution/results.json'),
                    design_sha256=f.sha(base/'design.json'),scope='No confirmation inference performed before this selection; no tuning on confirmation'))
    print(json.dumps(dict(selected=chosen['variant'],qualified=chosen['qualified'],events=chosen['events'])),flush=True)


def summarize(base,parsed,protocol,audit):
    METHODS=tuple(protocol['design'].get('confirmation_methods',globals()['METHODS']))
    first={}
    for r in sorted(parsed,key=lambda r:r['repetition']):
        if r['status']=='success':first.setdefault((r['dataset'],r['method']),r)
    common={d['id'] for d in protocol['datasets'] if all((d['id'],m) in first for m in METHODS)}
    summary=dict(audit=audit,planned_families=len(protocol['datasets']),common_families=len(common),panels={},paired={},selectivity={},regimes={})
    for regime in protocol['design']['regimes']:
        ids={d['id'] for d in protocol['datasets'] if d['regime']==regime}&common
        summary['regimes'][regime]=dict(families=len(ids),methods={m:{k:pooled([first[d,m] for d in sorted(ids)],k) for k in KINDS} for m in METHODS})
    for panel in ('IID','DCSstress','all'):
        ids={d['id'] for d in protocol['datasets'] if panel=='all' or (d['regime']=='DCSstress')==(panel=='DCSstress')}&common
        summary['panels'][panel]=dict(families=len(ids),methods={})
        for method in METHODS:
            rr=[first[d,method] for d in sorted(ids)]
            timed=[r for r in parsed if r['method']==method and (panel=='all' or (r['regime']=='DCSstress')==(panel=='DCSstress'))]
            metrics={}
            for kind in KINDS:
                tp,fp,fn=[np.array([r['events'][kind][k] for r in rr]) for k in ('TP','FP','FN')]
                metrics[kind]=dict(counts=pooled(rr,kind),F1=ratio_interval(2*tp,2*tp+fp+fn),recall=ratio_interval(tp,tp+fn),precision=ratio_interval(tp,tp+fp),FDR=ratio_interval(fp,tp+fp))
                site_fp=np.array([r['events'][kind]['candidate_FP'] for r in rr]);negative=np.array([r['events'][kind]['candidate_negative_sites'] for r in rr])
                site_correct=np.array([r['events'][kind]['candidate_TP']+r['events'][kind]['candidate_TN'] for r in rr]);sites=np.array([r['events'][kind]['candidate_sites'] for r in rr])
                metrics[kind].update(event_accuracy=ratio_interval(tp,tp+fp+fn),candidate_FPR=ratio_interval(site_fp,negative),candidate_accuracy=ratio_interval(site_correct,sites))
                metrics[kind]['counts'].update(candidate_negative_sites=int(negative.sum()),FP_outside_candidates=sum(r['events'][kind]['FP_outside_candidates'] for r in rr))
            familytimes=defaultdict(list)
            for r in timed:familytimes[r['family']].append(r)
            table=dict(events=metrics,wall=estimate([np.mean([r['wall'] for r in rs]) for rs in familytimes.values()]),
                       cpu=estimate([np.mean([r['cpu'] for r in rs if r['cpu'] is not None]) for rs in familytimes.values()]),
                       RSS_MiB=estimate([np.mean([r['rss']/1048576 for r in rs if r['rss'] is not None]) for rs in familytimes.values()]),
                       statuses={s:sum(r['status']==s for r in parsed if r['method']==method and (panel=='all' or (r['regime']=='DCSstress')==(panel=='DCSstress'))) for s in STATUSES})
            summary['panels'][panel]['methods'][method]=table
        # Paired family bootstrap: the same family indices in before and after.
        before=[first[d,'aioi_DTLX_before'] for d in sorted(ids)];after=[first[d,'aioi_DTLX_after'] for d in sorted(ids)]
        rng=np.random.default_rng(20261026);ix=rng.integers(len(ids),size=(5000,len(ids)))
        changes={}
        for kind,metric in [('T2','F1'),('D','recall'),('X','recall')]:
            values=[];boots=[]
            for rr in (before,after):
                tp,fp,fn=[np.array([r['events'][kind][k] for r in rr]) for k in ('TP','FP','FN')]
                num=2*tp if metric=='F1' else tp;den=2*tp+fp+fn if metric=='F1' else tp+fn
                values.append(num.sum()/den.sum() if den.sum() else None);dd=den[ix].sum(axis=1)
                boots.append(np.divide(num[ix].sum(axis=1),dd,out=np.full(len(ix),np.nan),where=dd>0))
            delta=boots[1]-boots[0];valid=np.isfinite(delta)
            changes[kind+'_'+metric]=dict(value=values[1]-values[0] if None not in values else None,ci95=np.quantile(delta[valid],[.025,.975]).tolist() if any(valid) else None,valid_bootstrap=int(sum(valid)))
        changes['wall_ratio']=ratio_interval([np.mean([r['wall'] for r in parsed if r['family']==a['family'] and r['method']=='aioi_DTLX_after']) for a in after],
                                            [np.mean([r['wall'] for r in parsed if r['family']==a['family'] and r['method']=='aioi_DTLX_before']) for a in before])
        summary['paired'][panel]=changes
        ss={}
        for candidate in METHODS:
            families=[];nodes=[];added_true=added_false=removed_true=removed_false=0
            for d in sorted(ids):
                a,b=first[d,candidate],first[d,'aioi_DTL'];present={f.digest(x['signature']) for x in a['duplications']};ds=b['duplications']
                cc=np.array([x['confidence'] for x in ds]);removed=np.array([f.digest(x['signature']) not in present for x in ds],float)
                covariance=float(np.mean((removed-removed.mean())*(cc.mean()-cc))) if ds else 0.
                variable=len(set(cc))>1;partial=len(set(removed))>1
                families.append(dict(family=a['family'],covariance=covariance,baseline_nodes=len(ds),variable_DCS=variable,partial_deletion=partial))
                nodes.extend(dict(family=a['family'],confidence=x['confidence'],removed=bool(r),correct=x['correct']) for x,r in zip(ds,removed))
                old={x['event']:x for x in ds};new={x['event']:x for x in a['duplications']}
                for e in old.keys()-new.keys():
                    if old[e]['correct']:removed_true+=1
                    else:removed_false+=1
                for e in new.keys()-old.keys():
                    if new[e]['correct']:added_true+=1
                    else:added_false+=1
            ss[candidate]=dict(all_families=estimate([x['covariance'] for x in families]),
                variable_DCS_families=estimate([x['covariance'] for x in families if x['variable_DCS']]),
                denominators=dict(families=len(families),baseline_D_present=sum(x['baseline_nodes']>0 for x in families),variable_DCS=sum(x['variable_DCS'] for x in families),
                                  variable_DCS_and_partial_deletion=sum(x['variable_DCS'] and x['partial_deletion'] for x in families),baseline_D_nodes=len(nodes)),
                strict_changes_vs_DTL=dict(added_TP=added_true,added_FP=added_false,removed_TP=removed_true,removed_FP=removed_false),families=families,nodes=nodes)
        delta=[b['covariance']-a['covariance'] for a,b in zip(ss['aioi_DTLX_before']['families'],ss['aioi_DTLX_after']['families'])]
        ss['paired_selectivity_change']=estimate(delta);summary['selectivity'][panel]=ss
    f.dump(base/'confirmation/summary.json',summary)
    print(json.dumps(dict(common_families=len(common),planned=summary['planned_families'],paired=summary['paired'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['calibration','confirmation']);p.add_argument('--directory',type=Path,default=BASE);o=p.parse_args()
    parsed,protocol,audit=collect(o.directory.resolve(),o.phase)
    if o.phase=='calibration':select(o.directory.resolve(),parsed,protocol)
    else:summarize(o.directory.resolve(),parsed,protocol,audit)
