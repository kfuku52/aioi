"""Paired family estimates and independent full-recompute DTLX reuse checks."""
import argparse,json,math,subprocess
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import dendropy,jsonschema
from dendropy.calculate import treecompare
from dtlx_reuse_final_study import ROOT,BASELINE,dump,sha,frozen
from conditions_verify import independent_sequence
from conditions_metrics import metrics
from trees import parse

def analyze(base):
    p=frozen(base);rows=json.loads((base/'results.json').read_text());pairs=defaultdict(dict)
    for r in rows:pairs[r['dataset']][r['method']]=r
    rng=np.random.default_rng(2026102119);results={}
    suites=['pure-X1','DTLX','X1-combined','MSC','MLMSC-II','all']
    def belongs(r,suite):return suite=='all' or r['suite']==suite or suite=='X1-combined' and r['eta_true'] is not None
    def family_mean(rs,field):
        family=defaultdict(list)
        for r in rs:
            x=r['metrics'][field] if field in r['metrics'] else r.get(field)
            if x is not None:family[r['family']].append(x)
        return float(np.mean([np.mean(v) for v in family.values()])) if family else None
    for suite in suites:
        subset=[r for r in rows if belongs(r,suite)];methods={};comparisons={}
        if not subset:continue
        for method in p['methods']:
            rs=[r for r in subset if r['method']==method];ok=[r for r in rs if 'metrics' in r];mse=family_mean(ok,'eta_squared_error')
            methods[method]=dict(statuses=dict(Counter(r['status'] for r in rs)),emitted=len(ok),family_mean_RF=family_mean(ok,'unrooted_rf_normalized'),family_mean_rooted_RF=family_mean(ok,'rooted_rf_normalized'),family_mean_quartet_error=family_mean(ok,'quartet_error'),family_mean_eta_MAE=family_mean(ok,'eta_absolute_error'),family_eta_RMSE=math.sqrt(mse) if mse is not None else None,family_eta_bias=family_mean(ok,'eta_bias'),median_eta=float(np.median([r['estimated_model']['eta'] for r in ok])) if ok else None,median_wall_seconds=float(np.median([r['wall_seconds'] for r in rs])),mean_wall_seconds=float(np.mean([r['wall_seconds'] for r in rs])),mean_cpu_seconds=float(np.mean([r['cpu_seconds'] for r in rs if 'cpu_seconds' in r])),mean_total_counted_evaluations=float(np.mean([r['total_counted_evaluations'] for r in ok])),mean_rss_bytes=float(np.mean([r['peak_rss_bytes'] for r in ok])))
        for method in list(p['methods'])[1:]:
            family_rf=defaultdict(list);family_eta=defaultdict(list);wall=[];counts=dict(RF_improved=0,RF_tied=0,RF_worse=0,eta_improved=0,eta_tied=0,eta_worse=0);missing=[]
            for key,pair in pairs.items():
                a=pair.get('DTLX');b=pair.get(method)
                if not a or not belongs(a,suite):continue
                if not b or 'metrics' not in a or 'metrics' not in b:missing.append(key);continue
                delta=b['metrics']['unrooted_rf_normalized']-a['metrics']['unrooted_rf_normalized'];family_rf[a['family']].append(delta);counts['RF_improved' if delta< -1e-12 else 'RF_worse' if delta>1e-12 else 'RF_tied']+=1;wall.append(b['wall_seconds']/a['wall_seconds'])
                if a['eta_absolute_error'] is not None:
                    delta=b['eta_absolute_error']-a['eta_absolute_error'];family_eta[a['family']].append(delta);counts['eta_improved' if delta< -1e-6 else 'eta_worse' if delta>1e-6 else 'eta_tied']+=1
            def interval(family):
                if not family:return None
                values=np.array([np.mean(v) for v in family.values()]);boot=values[rng.integers(len(values),size=(10000,len(values)))].mean(axis=1)
                return dict(families=len(values),mean_delta=float(values.mean()),CI95=np.quantile(boot,[.025,.975]).tolist())
            comparisons[method]=dict(**counts,paired_family_delta_RF=interval(family_rf),paired_family_delta_eta_MAE=interval(family_eta),median_paired_wall_ratio=float(np.median(wall)) if wall else None,missing_pairs=missing)
        results[suite]=dict(methods=methods,comparisons=comparisons)
    strata={}
    for eta in p['design']['eta']:
        rs=[r for r in rows if 'metrics' in r and r['eta_true']==eta]
        strata[str(eta)]={m:dict(eta_MAE=family_mean([r for r in rs if r['method']==m],'eta_absolute_error'),eta_bias=family_mean([r for r in rs if r['method']==m],'eta_bias'),RF=family_mean([r for r in rs if r['method']==m],'unrooted_rf_normalized')) for m in p['methods']}
    state_pairs=[(v['DTLX'],v['reuse']) for v in pairs.values() if set(v)=={'DTLX','reuse'} and all('metrics' in x for x in v.values())]
    state=dict(pairs=len(state_pairs),identical_tree=sum(Path(a['tree_path']).read_text()==Path(b['tree_path']).read_text() for a,b in state_pairs),identical_model=sum(a['estimated_model']==b['estimated_model'] for a,b in state_pairs),identical_scores=sum(a['scores']==b['scores'] for a,b in state_pairs),identical_evaluations=sum(a['total_counted_evaluations']==b['total_counted_evaluations'] for a,b in state_pairs),maximum_eta_difference=max(abs(a['estimated_model']['eta']-b['estimated_model']['eta']) for a,b in state_pairs),maximum_objective_difference=max(abs(a['scores']['objective_value']-b['scores']['objective_value']) for a,b in state_pairs))
    wall_family=defaultdict(list);cpu_ratios=[]
    for a,b in state_pairs:
        wall_family[a['family']].append(math.log(b['wall_seconds']/a['wall_seconds']))
        if a.get('cpu_seconds',0)>0:cpu_ratios.append(b['cpu_seconds']/a['cpu_seconds'])
    vals=np.array([np.mean(v) for v in wall_family.values()]);boot=vals[rng.integers(len(vals),size=(10000,len(vals)))].mean(axis=1)
    timing=dict(family_geometric_mean_wall_ratio=float(np.exp(vals.mean())),CI95_family_geometric_wall_ratio=np.exp(np.quantile(boot,[.025,.975])).tolist(),median_paired_cpu_ratio=float(np.median(cpu_ratios)),cpu_resolution_seconds=.01)
    result=dict(state_equivalence=state,timing=timing,runs=len(rows),statuses=dict(Counter(r['status'] for r in rows)),total_counted_cap=p['design']['total_counted_cap'],results=results,eta_strata=strata,limitations='Computation reuse only, single host and small families. No MSC regularization, partial outputs retained, no ILS/X event posterior or 1000-leaf inference claim.')
    dump(base/'analysis.json',result);print(json.dumps(result,indent=2))

def verify(base):
    p=frozen(base);rows=json.loads((base/'results.json').read_text());data={d['id']:d for d in json.loads((base/'datasets.json').read_text())};work=base/'verification';work.mkdir(exist_ok=True);schema=json.loads((ROOT/'schemas/run.schema.json').read_text());replaymax=seqmax=localmax=0.;rfchecks=localchecks=replays=0
    for row in rows:
        if 'metrics' not in row:continue
        folder=Path(row['output_directory']);record=json.loads((folder/'aioi.run.json').read_text());tree=Path(row['tree_path']);d=data[row['dataset']];truth=Path(d['truth']).read_text();text=tree.read_text();jsonschema.validate(record,schema)
        assert metrics(parse(truth),parse(text))==row['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kwargs=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted');a=dendropy.Tree.get(data=truth,**kwargs);b=dendropy.Tree.get(data=text,**kwargs);a.encode_bipartitions();b.encode_bipartitions();assert treecompare.symmetric_difference(a,b)==row['metrics'][key];rfchecks+=1
        m=record['model'];assert m['reconciliation']=='DTLX' and m['discordance_model']=='X1' and m['x_penalty']==0 and not m['coalescent_lengths_used']
        delta=abs(independent_sequence(record,tree)-record['scores']['log_sequence']);seqmax=max(seqmax,delta);assert delta<2e-7
        replay=work/d['id']/row['method'];replay.mkdir(parents=True,exist_ok=True);rates=replay/'rates.json';dump(rates,{k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']});command=[str(BASELINE),'evaluate','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',str(tree),'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--alignment',d['alignment'],'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+format(m['eta'],'.17g'),'--root-support','off'];dump(replay/'command.json',command);fresh=json.loads(subprocess.run(command,capture_output=True,text=True,check=True,timeout=60).stdout);dump(replay/'dense.json',fresh)
        for field in ['log_sequence','log_reconciliation']:
            delta=abs(fresh['scores'][field]-record['scores'][field]);replaymax=max(replaymax,delta);assert delta<1e-7
        assert abs(fresh['scores']['objective_value']+record['scores']['log_parameter_prior']-record['scores']['objective_value'])<1e-7;replays+=1
        total=record['search']['evaluations']+1+record['parameter_diagnostics']['diagnostic_evaluations'];assert total==row['total_counted_evaluations'] and total<=p['design']['total_counted_cap'];assert record['search']['evaluations']<=p['design']['search_cap']
        trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()];assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]));assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
        assert record.get('msc_eta') is None and record.get('local_msc') is None
        assert record['scores']['log_parameter_prior']==0 and m['criterion']=='ml'
        if row['method']=='reuse':
            cache=record['solver']['current_parameter_generation_cache']
            assert cache['entries']<=4096 and cache['accounted_bytes']<=67108864
        if d['eta_true'] is not None:assert abs(abs(m['eta']-d['eta_true'])-row['eta_absolute_error'])<1e-12
        init=record.get('dtlx_initialization')
        if init:assert record['scores']['objective_value']>=init['boundary_objective']-1e-7
    frozen(base);result=dict(status='passed',runs=len(rows),statuses=dict(Counter(r['status'] for r in rows)),dense_archived_raw_DTLX_replays=replays,maximum_dense_score_error=replaymax,independent_SciPy_sequence_checks=replays,maximum_sequence_error=seqmax,independent_DendroPy_RF_checks=rfchecks,independent_local_sequence_checks=localchecks,maximum_local_sequence_error=localmax,no_MSC_or_eta_penalty_and_eta_truth_verified=True,total_budget_includes_profiles_and_post_search_diagnostics=True,monotone_criterion_traces=True,source_binary_library_input_hashes_verified=True);dump(base/'verification.json',result);dump(base/'result-sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='result-sha256.json'});print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['analyze','verify']);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();globals()[o.phase](o.directory.resolve())
