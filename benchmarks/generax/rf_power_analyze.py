"""Audit the registered Grid Engine experiment; no inference or result selection."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import statistics

import dendropy
from dendropy.calculate import treecompare
import jsonschema
import numpy as np

import fair_compare as f
from rf_power_run import unchanged, stamp
from latest_six_refresh import METHODS, command
from event_accuracy import KINDS, Universe, truth_events, native_events, generax_events, score
from event_counts import CountInside, shape
from conditions_verify import independent_sequence
from trees import parse, metrics


def ratio(a,b):
    return a/b if b else None


def covariance(baseline, candidate):
    present={f.digest(d['signature']) for d in candidate}
    c=np.array([d['confidence'] for d in baseline])
    removed=np.array([f.digest(d['signature']) not in present for d in baseline],float)
    return float(np.mean((removed-removed.mean())*(c.mean()-c))) if len(c) else 0.


def audit_receipt(r,d,p,checks):
    key=r['key'];folder=Path(r['measurement']['folder'])
    assert f.digest(key)==r['key_sha256'] and f.inventory(folder)==r['inventory'], 'Receipt/inventory changed'
    engine=p['engines']['aioi' if r['method'].startswith('aioi') else 'GeneRax']
    expected=command(d,r['method'],engine,p['config'],folder)
    if r['method'].startswith('GeneRax'):
        expected[expected.index('--families')+1]=key['command'][key['command'].index('--families')+1]
        cfg=Path(expected[expected.index('--families')+1]);mapping=cfg.with_name('mapping.link')
        assert cfg.read_text()==f.families_text(d,mapping) and mapping.read_text()==d['mapping_link']
    assert expected==key['command']==f.read(folder/'command.json'), 'Actual argv differs'
    assert key['engine']==engine and key['host']==p['host'] and key['collector']==p['host']['collector']
    assert key['inputs']=={k:f.sha(v) for k,v in d['paths'].items() if k!='truth'}
    assert key['repetition']==r['repetition'] and key['budget']==120 and not r['reused']
    assert all(f.sha(path)==h for path,h in key['generated_configs'].items())
    assert r['measurement']['wall_seconds']>=0
    if r['measurement']['status']=='success':
        assert r['measurement']['exit_code']==0 and r['measurement']['finished_before_deadline']
    checks['inventories_and_keys']+=1


def collect(base):
    p=f.read(base/'protocol.json');unchanged(base,p)
    target=base/'confirmation/execution';raw=f.read(target/'results.json');data={d['id']:d for d in p['datasets']}
    checks=Counter();parsed=[];truths={};states={};topologies={};maximum=dict(sequence=0.,reconciliation=0.)
    schema=jsonschema.Draft202012Validator(f.read(f.ROOT/'schemas/run.schema.json'))
    receipts=[f.read(path) for path in sorted((target/'inputs').glob('*-r-1-*/receipt.json'))]
    for r in receipts:audit_receipt(r,data[r['dataset']],p,checks)
    for r in raw:
        d=data[r['dataset']];audit_receipt(r,d,p,checks);m=r['measurement']
        record={k:r[k] for k in ('dataset','family','method','regime','repetition','started_at')}
        record.update(profile=d['profile'],generator=d['generator'],status=m['status'],wall=m['wall_seconds'],cpu=m.get('cpu_seconds'),rss=m['process_peak_rss_bytes'])
        if m['status']!='success':parsed.append(record);continue
        folder=Path(m['folder'])
        try:
            if d['id'] not in truths:
                src=Path(d['directory']);species=(src/'species.nwk').read_text();history=f.read(src/'history.json')
                truth=truth_events(species,history,history['blocks'])
                assert truth==f.read(src/'event-truth.json')['events']
                truths[d['id']]=(truth,Universe(species,shape((src/'latent-H.nwk').read_text())))
            truth,universe=truths[d['id']]
            native=r['method'].startswith('aioi')
            if native:
                doc=f.read(folder/'aioi.run.json');schema.validate(doc)
                assert doc['software_version']==p['version'] and doc['runtime']['threads']==1
                assert doc['model']['reconciliation']==r['method'].split('_')[1]
                assert doc['model']['x_penalty']==0 and doc['model']['parameter_mode']=='ml' and doc['model']['substitution']=='JC'
                assert doc['model']['dtl_mode']=='undated' and doc['undated_branch_model']=='constant' and doc['model']['origin']['mode']=='uniform'
                assert 'event_inference' not in doc
                total=doc['search']['evaluations']+doc['search']['final_verification_evaluations']+(doc.get('parameter_diagnostics') or {}).get('diagnostic_evaluations',0)
                assert total<=p['config']['aioi_total_cap']
                treepath=folder/'aioi.gene_tree.nwk';pred=native_events(doc['outputs']['reconciliation_document'])
                state=doc['reconciliation_state']
                if r['method'] in ('aioi_DL','aioi_DLX'):assert state['transfer']==0 and not pred['T']
                if not r['method'].endswith('X'):assert not pred['X']
                record.update(eta=doc['model']['eta'],stop=doc['search']['stop_reason'],evaluations=doc['search']['evaluations'],total_evaluations=total)
                token=f.digest(dict(state=state,model=doc['model'],scores=doc['scores'],tree=treepath.read_text()))
                checks['native_contracts']+=1
                if r['repetition']==0:
                    independent=CountInside(state['species_tree'],state['mapping'],{k:state[k] for k in ('duplication','transfer','loss')},state['detection'],state['origin']).evaluate(shape(state['gene_tree']),state['eta'])['log_likelihood']
                    maximum['reconciliation']=max(maximum['reconciliation'],abs(independent-state['log_reconciliation']))
                    maximum['sequence']=max(maximum['sequence'],abs(independent_sequence(doc,str(treepath))-doc['scores']['log_sequence']))
                    assert max(maximum.values())<1e-7, maximum
                    checks['independent_native_likelihoods']+=1
            else:
                log=(folder/'stdout.log').read_text()+(folder/'stderr.log').read_text()
                assert 'GeneRax 2.1.3' in log and 'compiled without MPI' in log
                prefix=folder/'generax/reconciliations/family'
                pred=generax_events(Path(str(prefix)+'_reconciliated.xml'),Path(str(prefix)+'_eventCounts.txt'))
                treepath=folder/'generax/results/family/geneTree.newick'
                assert 'Reconciliation model: Undated'+r['method'].split('_')[1] in log
                assert 'Infer ML reconciliation: ON' in log and 'Enforcing gene tree root: OFF' in log
                stats=(folder/'generax/results/family/stats.txt').read_text()
                rates=re.search(r'Reconciliation rates = (.*)',stats)
                assert rates and len(rates[1].split())==(2 if r['method']=='GeneRax_DL' else 3)
                record.update(eta=None,stop='GeneRax command completed',evaluations=None,total_evaluations=None)
                token=f.digest(dict(tree=shape(treepath.read_text()),events=pred))
                checks['GeneRax_XML_counts_model_contracts']+=1
            k=r['dataset'],r['method']
            if k in states:assert states[k]==token,'Repeated scientific states differ'
            states[k]=token
            record['events']={kind:score(truth[kind],pred[kind],universe,kind,d['genes']-1) for kind in KINDS}
            mapping=dict(line.split() for line in Path(d['paths']['mapping']).read_text().splitlines()[1:])
            duplicates=[]
            for ev in pred['D']:
                partition=json.loads(ev)[0];a,b=[{mapping[g] for g in child} for child in partition]
                duplicates.append(dict(signature=partition,confidence=len(a&b)/len(a|b),correct=ev in truth['D'],event=ev))
            record.update(duplications=duplicates,scientific_hash=token)
            if k not in topologies:
                topologies[k]=metrics(parse(Path(d['paths']['truth']).read_text()),parse(treepath.read_text()))
            record['topology']=topologies[k]
            if r['repetition']==0:
                for rooted,field in ((False,'unrooted_rf'),(True,'rooted_rf')):
                    taxa=dendropy.TaxonNamespace();opts=dict(schema='newick',taxon_namespace=taxa,preserve_underscores=True,rooting='force-rooted' if rooted else 'force-unrooted')
                    a,b=[dendropy.Tree.get(path=path,**opts) for path in (d['paths']['truth'],str(treepath))]
                    assert treecompare.symmetric_difference(a,b)==record['topology'][field]
                    checks['independent_RF']+=1
        except (OSError,KeyError,ValueError,IndexError,jsonschema.ValidationError) as e:
            record.update(status='output-error',error=str(e));record.pop('events',None)
        parsed.append(record)
        if len(parsed)%120==0:print(dict(audited=len(parsed),planned=4320,checks=dict(checks)),flush=True)
    matrix={(r['dataset'],r['method'],r['repetition']):r for r in parsed}
    assert len(matrix)==len(parsed)
    for d in p['datasets']:
        for m in METHODS:
            for rep in range(3):
                if (d['id'],m,rep) not in matrix:
                    parsed.append(dict(dataset=d['id'],family=d['family'],profile=d['profile'],generator=d['generator'],regime=d['regime'],method=m,repetition=rep,status='missing',wall=None,cpu=None,rss=None))
    assert len(parsed)==4320
    allocations=[f.read(path) for path in sorted((target/'allocations').glob('*.json'))]
    assert len({a['family'] for a in allocations})==len(allocations)
    for a in allocations:assert a['slots']==1 and len(a['used_affinity'])==1 and len(a['allocated_affinity']) in (1,2) and a['node']==p['host']['node']
    unchanged(base,p)
    audit=dict(status='passed',verified_at=stamp(),planned_rows=4320,actual_rows=len(raw),statuses=dict(Counter(r['status'] for r in parsed)),warmup_rows=len(receipts),warmup_statuses=dict(Counter(r['measurement']['status'] for r in receipts)),checks=dict(checks),maximum_independent_error=maximum,allocated_families=len(allocations),no_reuse=True)
    f.dump(base/'parsed.json',parsed);f.dump(base/'verification.json',audit)
    return parsed,p,audit


def write_csv(path,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def pooled(rows,kind):
    names=('TP','FP','FN','true_events','predicted_events','candidate_sites','candidate_negative_sites','candidate_TP','candidate_TN','candidate_FP','FP_outside_candidates')
    t={k:sum(r['events'][kind][k] for r in rows) for k in names};tp,fp,fn=(t[k] for k in ('TP','FP','FN'))
    errors=[r['events'][kind]['predicted_events']-r['events'][kind]['true_events'] for r in rows]
    t.update(F1=ratio(2*tp,2*tp+fp+fn),precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),FDR=ratio(fp,tp+fp),event_jaccard=ratio(tp,tp+fp+fn),candidate_FPR=ratio(t['candidate_FP'],t['candidate_negative_sites']),candidate_accuracy=ratio(t['candidate_TP']+t['candidate_TN'],t['candidate_sites']),count_MAE=ratio(sum(abs(x) for x in errors),len(errors)),count_bias=ratio(sum(errors),len(errors)),count_exact_fraction=ratio(sum(x==0 for x in errors),len(errors)))
    return t


def bootstrap_indices(families, strata, rng, repetitions=10000):
    groups=defaultdict(list)
    for i,family in enumerate(families):groups[strata[family]].append(i)
    return np.concatenate([rng.choice(indices,size=(repetitions,len(indices)),replace=True) for key,indices in sorted(groups.items())],axis=1)


def summarize(base,parsed,p,audit):
    first={(r['dataset'],r['method']):r for r in parsed if r['repetition']==0}
    grouped=defaultdict(list)
    for r in parsed:grouped[r['dataset'],r['method']].append(r)
    data={d['id']:d for d in p['datasets']};families=sorted({d['family'] for d in data.values()})
    strata={d['family']:(d['generator'],d['regime']) for d in data.values()}
    ix=bootstrap_indices(families,strata,np.random.default_rng(p['registered_design']['seeds']['bootstrap']))
    family_index={fid:i for i,fid in enumerate(families)};summary=dict(audit=audit,independent_families=120,paired_alignments=240,accuracy_repetition=0,profiles={},contrasts=[])
    ff=[];ee=[]
    for profile in ('challenging','moderate'):
        ids=sorted(d['id'] for d in data.values() if d['profile']==profile)
        common=[d for d in ids if all(first[d,m]['status']=='success' for m in METHODS)]
        part=dict(planned_families=120,common_families=len(common),n100_goal_met=len(common)>=100,excluded_datasets=sorted(set(ids)-set(common)),truth_positive_families={k:sum(first[d,METHODS[0]]['events'][k]['true_events']>0 for d in common) for k in KINDS},methods={},generator_sensitivity={})
        for method in METHODS:
            rr=[first[d,method] for d in common]
            timed=[r for r in parsed if r['profile']==profile and r['method']==method]
            for d in ids:
                repeats=grouped[d,method];r=first[d,method]
                row=dict(dataset=d,family=data[d]['family'],profile=profile,generator=data[d]['generator'],regime=data[d]['regime'],method=method,status=r['status'],common_accuracy=d in common,
                    wall=statistics.median(x['wall'] for x in repeats) if all(x['wall'] is not None for x in repeats) else None,
                    cpu=statistics.median(x['cpu'] for x in repeats) if all(x['cpu'] is not None for x in repeats) else None,
                    peak_MiB=statistics.median(x['rss']/2**20 for x in repeats) if all(x['rss'] is not None for x in repeats) else None,
                    timed_repetitions=sum(x['wall'] is not None for x in repeats))
                if d in common:
                    baseline=first[d,'aioi_DTL']['duplications']
                    row.update(RF=r['topology']['unrooted_rf_normalized'],raw_RF=r['topology']['unrooted_rf'],rooted_RF=r['topology']['rooted_rf'],selectivity=covariance(baseline,r['duplications']),baseline_D_nodes=len(baseline),variable_DCS=len({x['confidence'] for x in baseline})>1)
                    for k in KINDS:
                        for metric in ('F1','precision','recall','FP','count_absolute_error','true_events'):
                            row[k+'_'+metric]=r['events'][k][metric]
                        ee.append(dict(dataset=d,family=r['family'],profile=profile,generator=r['generator'],regime=r['regime'],method=method,event=k,**r['events'][k]))
                ff.append(row)
            values=[r['topology']['unrooted_rf_normalized'] for r in rr]
            part['methods'][method]=dict(statuses={s:sum(r['status']==s for r in timed) for s in ('success','partial','failed','timeout','late-output','output-error','missing')},repetition0_statuses=dict(Counter(first[d,method]['status'] for d in ids)),RF_mean=float(np.mean(values)) if values else None,RF_median=float(np.median(values)) if values else None,RF_zero_fraction=ratio(sum(v==0 for v in values),len(values)),events={k:pooled(rr,k) for k in KINDS},stops=dict(Counter(r.get('stop') for r in timed)))
        for generator in p['registered_design']['generators']:
            gg=[d for d in common if data[d]['generator']==generator]
            part['generator_sensitivity'][generator]=dict(planned=60,common=len(gg),methods={m:dict(RF_mean=float(np.mean([first[d,m]['topology']['unrooted_rf_normalized'] for d in gg])) if gg else None,events={k:pooled([first[d,m] for d in gg],k) for k in KINDS}) for m in METHODS})
        summary['profiles'][profile]=part
        for a,b in p['registered_design']['analysis']['primary_contrasts']:
            delta=np.full(120,np.nan)
            for d in common:delta[family_index[data[d]['family']]]=first[d,a]['topology']['unrooted_rf_normalized']-first[d,b]['topology']['unrooted_rf_normalized']
            samples=delta[ix];counts=np.isfinite(samples).sum(axis=1)
            boot=np.divide(np.nansum(samples,axis=1),counts,out=np.full(len(ix),np.nan),where=counts>0);valid=boot[np.isfinite(boot)]
            summary['contrasts'].append(dict(profile=profile,first=a,second=b,n=len(common),delta_mean=float(np.nanmean(delta)) if common else None,ci95=np.quantile(valid,[.025,.975]).tolist() if len(valid) else None,ci98_75=np.quantile(valid,[.00625,.99375]).tolist() if len(valid) else None,adjusted_primary=profile=='challenging',negative_favors_first=True,valid_bootstrap=len(valid)))
    out=base/'analysis';out.mkdir(exist_ok=True)
    write_csv(out/'family-metrics.csv',ff);write_csv(out/'event-metrics.csv',ee)
    write_csv(out/'completion.csv',[{k:r.get(k) for k in ('dataset','family','profile','generator','regime','method','repetition','status','wall','cpu','rss','stop')} for r in parsed])
    f.dump(out/'summary.json',summary);f.dump(out/'bootstrap.json',dict(seed=p['registered_design']['seeds']['bootstrap'],draws=10000,stratified_by=['generator','regime'],family_order=families,indices_sha256=f.digest(ix.tolist()),same_indices_across_profiles_and_methods=True))
    f.dump(out/'analysis-provenance.json',dict(analyzer_sha256=f.sha(__file__),protocol_sha256=f.sha(base/'protocol.json'),results_sha256=f.sha(base/'confirmation/execution/results.json'),parsed_sha256=f.sha(base/'parsed.json')))
    print(json.dumps(dict(common={k:v['common_families'] for k,v in summary['profiles'].items()},contrasts=summary['contrasts'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args()
    base=args.directory.resolve();parsed,p,audit=collect(base);summarize(base,parsed,p,audit)
