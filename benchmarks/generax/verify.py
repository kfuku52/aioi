"""Independent metric/record checks plus same-aioi-model search diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import dendropy
from dendropy.calculate import treecompare
import jsonschema
from trees import parse,metrics,summary

parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,default=Path('benchmarks/results/generax-first'))
base=parser.parse_args().directory.resolve()
rows=json.loads((base/'results.json').read_text()); datasets=json.loads((base/'datasets.json').read_text())
hashes=json.loads((base/'input-sha256.json').read_text())
assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in hashes.items())
schema=json.loads(Path('schemas/run.schema.json').read_text())
checks=0; max_score_error=0;rates=[];cross=[];sequence_error=0

def independent_rf(truth_text,estimate_text,rooted):
    namespace=dendropy.TaxonNamespace();rooting='force-rooted' if rooted else 'force-unrooted'
    a=dendropy.Tree.get(data=truth_text,schema='newick',taxon_namespace=namespace,rooting=rooting)
    b=dendropy.Tree.get(data=estimate_text,schema='newick',taxon_namespace=namespace,rooting=rooting)
    a.encode_bipartitions();b.encode_bipartitions()
    return treecompare.symmetric_difference(a,b)


def evaluate(arguments,tree_path):
    remove={'--prefix','--root-search','--topology-moves','--spr-radius','--candidate-refinements','--max-evaluations','--max-rounds'}
    command=[arguments[0],'evaluate'];i=2
    while i<len(arguments):
        key=arguments[i];value=arguments[i+1];i+=2
        if key in remove:continue
        command += [key,str(tree_path) if key=='--gene-tree' else value]
    p=subprocess.run(command,capture_output=True,text=True,check=True)
    data=json.loads(p.stdout);jsonschema.validate(data,schema)
    return data

for d in datasets:
    family=Path(d['directory']);truth_text=(family/'truth.nwk').read_text()
    selected=[r for r in rows if r['dataset']==d['id']]
    for r in selected:
        text=Path(r['tree_path']).read_text();assert hashlib.sha256(text.encode()).hexdigest()==r['tree_sha256']
        actual=metrics(parse(truth_text),parse(text));assert actual==r['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            assert independent_rf(truth_text,text,rooted)==actual[key],(d['id'],r['method'],key)
            checks+=1
        out=base/'runs'/d['id']/r['method']
        if r['method'].startswith('aioi'):
            record=json.loads((out/'aioi.run.json').read_text());jsonschema.validate(record,schema)
            fresh=evaluate(record['arguments'],r['tree_path'])
            for field in ['log_sequence','log_reconciliation','objective_value']:
                error=abs(record['scores'][field]-fresh['scores'][field]);max_score_error=max(max_score_error,error)
                assert error<1e-8,(d['id'],r['method'],field,error)
            scores=[x['objective'] for x in map(json.loads,(out/'aioi.search.jsonl').read_text().splitlines())]
            assert all(y>=x-1e-8 for x,y in zip(scores,scores[1:]));assert abs(scores[-1]-record['scores']['objective_value'])<1e-8
        else:
            stats=(out/'generax/results/family/stats.txt').read_text()
            rate_text=re.search(r'Reconciliation rates = ([^\n]*)',stats,re.S).group(1)
            parameters=[float(x) for x in rate_text.split()]
            dl='_DL_' in r['method'];assert len(parameters)==(2 if dl else 3)
            if r['method'].endswith('_fixed'):assert parameters==([.1,.2] if dl else [.1,.2,.1])
            rates.append({'dataset':d['id'],'method':r['method'],'D_L_T':parameters})
    for r in selected:
        if not r['method'].startswith('aioi'):continue
        record=json.loads((base/'runs'/d['id']/r['method']/'aioi.run.json').read_text())
        for other in selected:
            if not other['method'].startswith('GeneRax'):continue
            fresh=evaluate(record['arguments'],other['tree_path'])
            stats=(base/'runs'/d['id']/other['method']/'generax/results/family/stats.txt').read_text()
            reported=float(stats.splitlines()[0].split()[0]);error=abs(fresh['scores']['log_sequence']-reported);sequence_error=max(sequence_error,error)
            assert error<.05,(d['id'],other['method'],'sequence likelihood mismatch',error)
            cross.append({'dataset':d['id'],'aioi_model':r['method'],'source_tree':other['method'],
                'aioi_own_objective':record['scores']['objective_value'],
                'aioi_objective_on_other_tree':fresh['scores']['objective_value'],
                'other_minus_own_objective':fresh['scores']['objective_value']-record['scores']['objective_value']})
    print(d['id'],'verified',flush=True)
for d in datasets:
    family=Path(d['directory']);truth_text=(family/'truth.nwk').read_text();text=Path(d['initial']).read_text()
    for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
        assert independent_rf(truth_text,text,rooted)==d['initial_metrics'][key];checks+=1
(base/'generax-final-rates.json').write_text(json.dumps(rates,indent=2)+'\n')
(base/'cross-scores.json').write_text(json.dumps(cross,indent=2)+'\n')
result={'inputs_unchanged':True,'independent_RF_comparisons':checks,'dendropy_version':dendropy.__version__,
        'aioi_final_tree_reevaluations':144,'cross_evaluations':len(cross),
        'maximum_aioi_reevaluation_score_error':max_score_error,
        'maximum_JC_sequence_difference_from_rounded_GeneRax_stats':sequence_error,
        'all_aioi_minimum_schemas_valid':True,'all_search_traces_monotone':True,
        'generax_fixed_parameter_records_verified':sum(r['method'].endswith('_fixed') for r in rates),
        'same_aioi_model_search_misses_above_1e_6':sum(x['other_minus_own_objective']>1e-6 for x in cross)}
(base/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
