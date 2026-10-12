"""Independent RF and fixed-final-parameter checks for the held-out ML study."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
import dendropy,jsonschema
from dendropy.calculate import treecompare
from trees import metrics,parse

def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True)
    o=p.parse_args();base=o.directory.resolve();exe=o.aioi.resolve()
    rows=json.loads((base/'results.json').read_text());datasets={x['id']:x for x in json.loads((base/'datasets.json').read_text())}
    assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
    schema=json.loads(Path('schemas/run.schema.json').read_text());work=base/'verification';work.mkdir(exist_ok=True)
    checks=0;reevaluations=0;maximum=0;sequence_error=0;cross=[];rates=[]
    def evaluate(record,tree,allow_zero=False):
        m=record['model'];inputs=record['inputs']
        command=[str(exe),'evaluate','--parameter-mode','fixed','--datatype','dna','--model',m['substitution'],
                 '--species-tree',inputs['species_tree']['path'],'--gene-tree',str(tree),
                 '--alignment',inputs['alignment']['path'],'--mapping',inputs['mapping']['path'],
                 '--species-units','topology','--dtl-mode','undated','--reconciliation',m['reconciliation'],
                 '--origin',m['origin']['mode'],'--ascertainment',m['ascertainment']]
        if m['reconciliation']!='none':
            (work/'rates.json').write_text(json.dumps({k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']})+'\n')
            command+=['--dtl-parameters',str(work/'rates.json')]
        if m['reconciliation']=='DTLX':command+=['--x-rate',f'fixed:{m["eta"]:.17g}']
        result=subprocess.run(command,capture_output=True,text=True)
        if result.returncode not in ([0,4] if allow_zero else [0]):raise RuntimeError((command,result.stderr,result.returncode))
        fresh=json.loads(result.stdout);jsonschema.validate(fresh,schema)
        if result.returncode==4:
            assert allow_zero and not fresh['scores']['feasible'] and fresh['scores']['log_reconciliation'] is None and fresh['scores']['log_sequence'] is not None
        return fresh
    for r in rows:
        d=datasets[r['dataset']];family=Path(d['directory']);truth=(family/'truth.nwk').read_text();text=Path(r['tree_path']).read_text()
        assert r['status']=='success' and r['exit_code']==0
        assert hashlib.sha256(text.encode()).hexdigest()==r['tree_sha256']
        actual=metrics(parse(truth),parse(text));assert actual==r['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(data=truth,**kw);b=dendropy.Tree.get(data=text,**kw);a.encode_bipartitions();b.encode_bipartitions()
            assert treecompare.symmetric_difference(a,b)==actual[key];checks+=1
        out=base/f'repetition-{r["repetition"]}'/'runs'/r['dataset']/r['method']
        if r['method'].startswith('aioi'):
            record=json.loads((out/'aioi.run.json').read_text());jsonschema.validate(record,schema)
            assert record['model']['parameter_mode']=='ml';fresh=evaluate(record,r['tree_path']);reevaluations+=1
            for field in ['log_sequence','log_reconciliation','objective_value']:
                error=abs(fresh['scores'][field]-record['scores'][field]);maximum=max(maximum,error);assert error<1e-7
            trace=[json.loads(x)['objective'] for x in (out/'aioi.search.jsonl').read_text().splitlines()]
            assert all(y>=x-1e-8 for x,y in zip(trace,trace[1:]));assert abs(trace[-1]-record['scores']['objective_value'])<1e-7
            if r['repetition']==0:
                for other in [x for x in rows if x['dataset']==r['dataset'] and x['repetition']==0 and x['method'].startswith('GeneRax')]:
                    f=evaluate(record,other['tree_path'],allow_zero=True);other_out=base/'repetition-0'/'runs'/r['dataset']/other['method']
                    stats=(other_out/'generax/results/family/stats.txt').read_text();error=abs(f['scores']['log_sequence']-float(stats.splitlines()[0].split()[0]));sequence_error=max(sequence_error,error);assert error<.05
                    cross.append({'dataset':r['dataset'],'aioi_method':r['method'],'source_tree':other['method'],
                                  'fixed_final_parameters':True,'feasible':f['scores']['feasible'],
                                  'other_minus_own_objective':f['scores']['objective_value']-record['scores']['objective_value'] if f['scores']['feasible'] else None,
                                  'infeasible_meaning':None if f['scores']['feasible'] else 'zero reconciliation probability under fixed final aioi parameters, delta=-infinity'})
        else:
            stats=(out/'generax/results/family/stats.txt').read_text();values=[float(x) for x in re.search(r'Reconciliation rates = ([^\n]*)',stats).group(1).split()]
            assert len(values)==(2 if '_DL_' in r['method'] else 3)
            rates.append({'dataset':r['dataset'],'method':r['method'],'repetition':r['repetition'],'D_L_T':values})
        print(r['dataset'],r['method'],r['repetition'],'verified',flush=True)
    # Timing repetitions do not multiply the number of independent families.
    deterministic=all(len({r['tree_sha256'] for r in rows if r['dataset']==d and r['method']==m})==1
                      for d,m in {(r['dataset'],r['method']) for r in rows})
    result={'inputs_unchanged':True,'independent_RF_comparisons':checks,'dendropy_version':dendropy.__version__,
            'aioi_fixed_final_parameter_reevaluations':reevaluations,'maximum_score_error':maximum,
            'maximum_JC_sequence_difference_from_rounded_GeneRax_stats':sequence_error,'all_minimum_schemas_valid':True,
            'all_search_traces_monotone':True,'timing_repetitions_identical_tree_bytes':deterministic,
            'cross_evaluations':len(cross),'cross_zero_probability_cases':sum(not x['feasible'] for x in cross),
            'distinct_same_model_search_misses':len({(x['dataset'],x['aioi_method']) for x in cross if x['feasible'] and x['other_minus_own_objective']>1e-6})}
    (base/'cross-scores.json').write_text(json.dumps(cross,indent=2)+'\n');(base/'generax-final-rates.json').write_text(json.dumps(rates,indent=2)+'\n')
    (base/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
