"""Independent RF / SciPy sequence pruning and native dense score replay."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import dendropy,jsonschema
from dendropy.calculate import treecompare
from conditions_verify import independent_sequence
from conditions_metrics import metrics
from trees import parse
from dtlx_generate import dump


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);o=p.parse_args()
    base=o.directory.resolve();exe=o.aioi.resolve();rows=json.loads((base/'results.json').read_text());data={d['id']:d for d in json.loads((base/'datasets.json').read_text())};work=base/'verification';work.mkdir(exist_ok=True)
    schema=json.loads(Path('schemas/run.schema.json').read_text());max_seq=max_score=max_nesting=0.;rf_checks=0;score_checks=0;seq_checks=0;nesting_checks=0;incumbent_checks=0
    assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
    def evaluate(record,tree,model=None,eta=None):
        m=record['model'];inputs=record['inputs'];dump(work/'rates.json',{k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']})
        rec=model or m['reconciliation'];command=[str(exe),'evaluate','--parameter-mode','fixed','--species-tree',inputs['species_tree']['path'],'--gene-tree',str(tree),'--alignment',inputs['alignment']['path'],'--mapping',inputs['mapping']['path'],'--datatype','dna','--model','JC','--species-units','topology','--dtl-mode','undated','--origin','uniform','--ascertainment','at-least-one','--reconciliation',rec,'--dtl-parameters',str(work/'rates.json')]
        if rec=='DTLX':command+=['--x-rate','fixed:'+format(m['eta'] if eta is None else eta,'.17g')]
        result=subprocess.run(command,capture_output=True,text=True,timeout=60);assert result.returncode==0,(command,result.stderr)
        fresh=json.loads(result.stdout);jsonschema.validate(fresh,schema);return fresh
    for row in rows:
        if row['status'] not in ['success','partial']:continue
        d=data[row['dataset']];text=Path(row['tree_path']).read_text();truth=Path(d['truth']).read_text();assert row['tree_sha256']==hashlib.sha256(text.encode()).hexdigest()
        assert metrics(parse(truth),parse(text))==row['metrics'];assert metrics(parse(Path(d['latent']).read_text()),parse(text))==row['latent_metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(data=truth,**kw);b=dendropy.Tree.get(data=text,**kw);a.encode_bipartitions();b.encode_bipartitions();assert treecompare.symmetric_difference(a,b)==row['metrics'][key];rf_checks+=1
        record=json.loads((Path(row['output_directory'])/'aioi.run.json').read_text());jsonschema.validate(record,schema);fresh=evaluate(record,row['tree_path']);score_checks+=1
        for field in ['log_sequence','log_reconciliation','objective_value']:
            delta=abs(fresh['scores'][field]-record['scores'][field]);max_score=max(max_score,delta);assert delta<1e-7
        delta=abs(independent_sequence(record,row['tree_path'])-record['scores']['log_sequence']);max_seq=max(max_seq,delta);seq_checks+=1;assert delta<2e-7
        trace=[json.loads(x) for x in (Path(row['output_directory'])/'aioi.search.jsonl').read_text().splitlines()]
        assert all(y['objective']>=x['objective']-1e-8 for x,y in zip(trace,trace[1:]));assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
        if row['method']=='DTL':
            zero=evaluate(record,row['tree_path'],'DTLX',0);delta=abs(zero['scores']['objective_value']-fresh['scores']['objective_value']);max_nesting=max(max_nesting,delta);assert delta<1e-10;nesting_checks+=1
        init=record.get('dtlx_initialization')
        if init:
            assert record['scores']['objective_value']>=init['boundary_objective']-1e-8 and record['model']['reconciliation']=='DTLX';assert record['search']['evaluations']<=init['shared_evaluation_cap'];incumbent_checks+=1
    provenance=base/'provenance.json';checks={}
    if provenance.exists():
        pr=json.loads(provenance.read_text());checks={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in pr['executables_and_libraries_sha256'].items()};assert all(checks.values())
        native={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in pr['source_sha256'].items() if f.startswith(('src/','include/','cmake/')) or f=='CMakeLists.txt'};assert all(native.values())
    manifest=json.loads(Path('aioi_codex_spec_v0.3.0/manifest_sha256.json').read_text());assert all(hashlib.sha256((Path('aioi_codex_spec_v0.3.0')/f).read_bytes()).hexdigest()==h for f,h in manifest['files'].items())
    result=dict(status='passed',inputs_unchanged=True,original_bundle_manifest_unchanged=True,independent_RF_checks=rf_checks,fixed_score_dense_replays=score_checks,max_dense_score_delta=max_score,independent_SciPy_sequence_checks=seq_checks,max_SciPy_sequence_delta=max_seq,DTLX_eta0_equals_DTL_checks=nesting_checks,max_nesting_delta=max_nesting,DTLX_incumbent_and_shared_cap_checks=incumbent_checks,schemas_valid=True,global_best_traces_monotone=True,binaries_unchanged=checks)
    dump(base/'verification.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':main()
