"""Independent scientific records, budget/selection and preservation audit.

Run after timed work, never concurrently with its serial timing experiment.
SciPy pruning and DendroPy RF are independent of aioi's sequence/tree kernels.
The archived pre-reuse engine replays the reported fitted DTLX score.
"""
import argparse, collections, hashlib, json, math, os, statistics, subprocess, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import dendropy, jsonschema
from dendropy.calculate import treecompare
from conditions_verify import independent_sequence
from rate_reuse_study import scientific_diagnostics
from conditions_metrics import metrics
from trees import parse
read=lambda p:json.loads(p.read_text())
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ENV=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')

def main(base):
    protocol=read(base/'protocol.json');cfg=protocol['design'];analysis=read(base/'analysis.json')
    data={d['id']:d for d in read(base/'datasets.json')};work=read(base/'equal-work-results.json');wall=read(base/'equal-time-results.json')
    checks=collections.Counter();seqmax=densemax=0.;known=set();outputs={};schema=read(ROOT/'schemas/run.schema.json')
    for group in ['source_sha256','binary_sha256','original_sha256']:
        for name,h in protocol[group].items():assert sha(ROOT/name)==h,name;checks[group]+=1
    for name,h in read(base/'input-sha256.json').items():assert sha(base/name)==h,name;checks['input_sha256']+=1
    bundle=ROOT/'aioi_codex_spec_v0.3.0';manifest=read(bundle/'manifest_sha256.json')
    for name,h in manifest['files'].items():assert sha(bundle/name)==h,name;checks['original_manifest_files']+=1
    with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as z:
        for name in z.namelist():
            if not name.endswith('/'):
                assert z.read(name)==(ROOT/name).read_bytes(),name;checks['original_zip_files']+=1
    for row in work:
        if row['exit_code'] in [0,6]:outputs[Path(row['folder'])]=(row['dataset'],row['total_cap'],row)
    for row in wall:
        attempts=row['attempts'];eligible=[];completed=0
        for i,a in enumerate(attempts):
            assert a['total_cap']==cfg['portfolio_total_caps'][i]
            assert not a['eligible'] or a['exit_code'] in [0,6] and a['finished_before_deadline'] and a['selection_check_seconds']<row['budget_seconds']
            if a['exit_code'] in [0,6]:
                r=read(Path(a['folder'])/'aioi.run.json');count=r['search']['evaluations']+1+r['parameter_diagnostics']['diagnostic_evaluations'];assert count<=a['total_cap'];completed+=count
                if a['eligible']:eligible.append((r['scores']['objective_value'],Path(a['folder'])));outputs[Path(a['folder'])]=(row['dataset'],a['total_cap'],None)
            checks['wall_attempts']+=1
        assert completed==row['completed_total_counted']
        assert sum(a['total_cap'] for a in attempts)==row['launched_counted_allowances']
        if eligible:
            winner=max(eligible,key=lambda a:a[0]);assert str(winner[1])==row['selected_folder'];assert row['objective']==winner[0]
            outputs[winner[1]]=(row['dataset'],row['selected_total_cap'],row)
        else:assert row['selected_folder'] is None and row['status']=='no_completed_result'
        assert row['overrun_seconds']==max(0,row['wall_seconds']-row['budget_seconds'])
        checks['wall_portfolios']+=1
    assert checks['wall_portfolios']==analysis['equal_time_portfolios']
    pairs=collections.defaultdict(dict)
    for row in work:pairs[row['dataset']][row['method']]=row
    for identifier,g in pairs.items():
        if not all(r['exit_code'] in [0,6] for r in g.values()):continue
        a,b=[read(Path(g[m]['folder'])/'aioi.run.json') for m in ['baseline','reuse']]
        for key in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization']:assert a[key]==b[key],(identifier,key)
        assert scientific_diagnostics(a['parameter_diagnostics'])==scientific_diagnostics(b['parameter_diagnostics']),(identifier,'scientific_diagnostics')
        for suffix in ['gene_tree.nwk','search.jsonl']:assert (Path(g['baseline']['folder'])/('aioi.'+suffix)).read_bytes()==(Path(g['reuse']['folder'])/('aioi.'+suffix)).read_bytes()
        checks['exact_scientific_state_pairs']+=1
    dense=ROOT/'build-msc-eta-v2/aioi';old=read(ROOT/'benchmarks/results/dtlx-reuse-heldout-final/protocol.json')
    for p in [dense,*[p for p in (dense.parent/'lib').glob('*') if p.is_file()]]:assert sha(p)==old['binary_sha256'][str(p.relative_to(ROOT))]
    destination=base/'independent-scores';destination.mkdir(exist_ok=True)
    # All returned equal-work and selected wall-time records are checked. Earlier
    # eligible checkpoints also get schema, budget and monotonicity checks;
    # independent numerical replay is de-duplicated by scientific input/state.
    for folder,(identifier,cap,row) in outputs.items():
        record=read(folder/'aioi.run.json');jsonschema.validate(record,schema);d=data[identifier];m=record['model'];s=record['scores'];tree=folder/'aioi.gene_tree.nwk'
        assert m['criterion']=='ml' and m['x_penalty']==0 and m['reconciliation']=='DTLX' and not m['coalescent_lengths_used']
        assert record['msc_eta'] is None and record['local_msc'] is None and record['runtime']['threads']==1
        assert s['objective_value']==s['log_sequence']+s['log_reconciliation']+s['log_parameter_prior'] and s['log_parameter_prior']==0
        count=record['search']['evaluations']+1+record['parameter_diagnostics']['diagnostic_evaluations'];assert count<=cap and record['search']['evaluations']<=cap-29
        trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()]
        assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]));assert abs(trace[-1]['objective']-s['objective_value'])<1e-7
        checks['record_contract_budget_monotonicity']+=1
        if row is None:continue
        assert row['total_counted']==count and row['eta']==m['eta'] and row['objective']==s['objective_value']
        assert row['eta_absolute_error']==(abs(m['eta']-d['eta_true']) if d['eta_true'] is not None else None)
        actual=metrics(parse(Path(d['truth']).read_text()),parse(tree.read_text()));assert actual==row['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(data=Path(d['truth']).read_text(),**kw);b=dendropy.Tree.get(data=tree.read_text(),**kw);a.encode_bipartitions();b.encode_bipartitions()
            assert treecompare.symmetric_difference(a,b)==actual[key];checks['independent_RF']+=1
        identity=hashlib.sha256((identifier+tree.read_text()+json.dumps(m,sort_keys=True)).encode()).hexdigest()
        if identity in known:continue
        known.add(identity);delta=abs(independent_sequence(record,tree)-s['log_sequence']);seqmax=max(seqmax,delta);assert delta<2e-7;checks['independent_SciPy_sequence']+=1
        folder2=destination/identity;folder2.mkdir(exist_ok=True);rates=folder2/'rates.json';dump(rates,{k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']})
        command=[str(dense),'evaluate','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',str(tree),'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--alignment',d['alignment'],'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+format(m['eta'],'.17g'),'--root-support','off']
        dump(folder2/'command.json',command)
        if (folder2/'dense.json').exists():fresh=read(folder2/'dense.json')
        else:fresh=json.loads(subprocess.run(command,capture_output=True,text=True,check=True,timeout=60,env=ENV).stdout);dump(folder2/'dense.json',fresh)
        for k in ['log_sequence','log_reconciliation','objective_value']:
            delta=abs(fresh['scores'][k]-s[k]);densemax=max(densemax,delta);assert delta<1e-7
        checks['archived_dense_raw_DTLX_replay']+=1
    for row in read(base/'kernel-results.json'):
        if row['exit_code']!=0:continue
        r=read(Path(row['folder'])/'stdout.log');p=r['profile'];ph=p['phases'];n=r['measured_repeats']+1
        assert len(r['samples_seconds'])==r['measured_repeats'] and r['warmups']==1
        if r['mode']=='rates':assert ph['dtl_backend']['calls']==4*n and ph['reconciliation_evaluate']['calls']==3*n
        else:
            assert r['fit_total_evaluations']<=n*(1000 if r['genes']<=32 else 200)
            assert ph['dtl_parameter_fit']['calls']==n
        assert abs(sum(v['exclusive_seconds'] for v in ph.values())-ph['run']['inclusive_seconds'])<1e-8
        checks['kernel_work_profiles']+=1
    import re
    children=[a for r in wall for a in r['attempts']]
    for row in [*work,*children,*read(base/'kernel-results.json')]:
        raw=(Path(row['folder'])/'stderr.log').read_text();match=re.search(r'([0-9]+)\s+maximum resident set size',raw)
        peak=int(match[1]) if match else None
        assert peak==row['process_peak_rss_bytes']
        assert not row['resource_fallback'] and peak is not None
        checks['exact_process_RSS_including_timeouts']+=1
    for row in wall:
        assert row['memory_complete'] and row['process_peak_rss_bytes']==max(a['process_peak_rss_bytes'] for a in row['attempts'])
        checks['whole_portfolio_RSS']+=1
    for folder,(_,_,_) in outputs.items():
        record=read(folder/'aioi.run.json');d=record['parameter_diagnostics']
        if 'DTL_rate_cache_peak_accounted_bytes' in d:
            assert d['DTL_rate_cache_peak_accounted_bytes']<=d['DTL_rate_cache_accounting_limit_bytes']==4194304
            assert d['DTL_rate_cache_entry_limit']==4 and d['DTL_rate_score_entry_limit']==512
            assert d['DTL_rate_retired_entry_limit']==3 and d['DTL_rate_active_backend_excluded_from_byte_cap'] is True
            checks['retained_rate_cache_accounting']+=1
    # Independently derive family means from the selected records, not bootstrap
    # metadata or copies of the analysis calculations.
    family=collections.defaultdict(lambda:collections.defaultdict(list))
    for row in wall:
        if row['status']!='returned':continue
        r=read(Path(row['selected_folder'])/'aioi.run.json');d=data[row['dataset']]
        rf=metrics(parse(Path(d['truth']).read_text()),parse(r['outputs']['gene_tree_newick']))['unrooted_rf_normalized']
        if d['eta_true'] is not None:family['eta_MAE'][row['method'],row['family']].append(abs(r['model']['eta']-d['eta_true']))
        family['unrooted_RF'][row['method'],row['family']].append(rf)
    for metric,suite in [('eta_MAE','known-eta'),('unrooted_RF','all')]:
        for method in ['baseline','reuse']:
            value=statistics.mean(statistics.mean(v) for (m,f),v in family[metric].items() if m==method)
            assert abs(value-analysis['equal_time_paired_metrics'][suite]['metrics'][metric][method])<1e-14
            checks['independent_family_point_estimates']+=1
    result=dict(status='passed',checks=dict(checks),maximum_SciPy_sequence_error=seqmax,maximum_archived_dense_score_error=densemax,
        dense_source='d70679f frozen build-msc-eta-v2',audit_excluded_from_timed_budgets=True,
        limits='Exact process peaks include timed-out work; retained byte limits are accounting, not total RSS. Unique state numerical checks deduplicated; all selected/equal-work records have independent RF and contracts. Held-out small families and fixed-work scales, no acceptance/full-inference claim.')
    dump(base/'independent-verification.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();main(a.directory.resolve())
