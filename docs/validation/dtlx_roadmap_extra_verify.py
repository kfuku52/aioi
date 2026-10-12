"""Independent direct X2 convolution and the same-budget sequence ablation."""
import importlib.util
import json
import math
import subprocess
import sys
from fractions import Fraction as Q
from pathlib import Path

import dendropy
import jsonschema
import numpy as np
from dendropy.calculate import treecompare

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from conditions_verify import independent_sequence
from dtlx_identifiability import sha

EXE=ROOT/'install-dtlx-improved/bin/aioi'
BASE=ROOT/'benchmarks/results/dtlx-roadmap-extra-verification'
BASE.mkdir(parents=True,exist_ok=True)
assert not (BASE/'verification.json').exists()
old=ROOT/'benchmarks/results/msc-mechanism-study'
data={d['id']:d for d in json.loads((old/'datasets.json').read_text())}
schema=json.loads((ROOT/'schemas/run.schema.json').read_text())
maximum=0;sequence_checks=0;rf_checks=0
for row in json.loads((ROOT/'benchmarks/results/msc-sequence-ablation/results.json').read_text()):
    assert row['status']=='success';d=data[row['dataset']]
    record=json.loads((Path(row['output_directory'])/'aioi.run.json').read_text());jsonschema.validate(record,schema)
    assert record['model']['reconciliation']=='none' and record['search']['evaluations']<=500000
    score=independent_sequence(record,Path(row['tree_path']));delta=abs(score-record['scores']['objective_value'])
    maximum=max(maximum,delta);assert delta<1e-7;sequence_checks+=1
    for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
        ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
        a=dendropy.Tree.get(path=d['truth'],**kw);b=dendropy.Tree.get(path=row['tree_path'],**kw)
        a.encode_bipartitions();b.encode_bipartitions();assert treecompare.symmetric_difference(a,b)==row['metrics'][key];rf_checks+=1

spec=importlib.util.spec_from_file_location('x1',ROOT/'reference/verify_x1_channel.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
trees=oracle.trees(tuple('abcd'));texts=[oracle.key(t)+';' for t in trees]
def with_lengths(t):
    if isinstance(t,str):return t+':0.1'
    return '('+with_lengths(t[0])+','+with_lengths(t[1])+'):0.1'
x2=ROOT/'benchmarks/results/x2-reference-study';checks=[];xmaximum=0;zero=0;fixed=0
for shared in sorted((old/'strata').iterdir()):
    folder=x2/shared.name
    fitted=[json.loads(line) for line in (folder/'profiles.jsonl').read_text().splitlines()]
    sample=next(d for d in data.values() if d['stratum']==shared.name and d['sites']==100)
    for fit in fitted:
        work=BASE/'X2'/shared.name/fit['id'];work.mkdir(parents=True,exist_ok=True)
        rates=work/'rates.json';rates.write_text(json.dumps(dict(duplication=fit['D'],transfer=fit['T'],loss=fit['L']))+'\n')
        weights=[]
        for i,text in enumerate(texts):
            tree=work/f'H{i}.nwk';tree.write_text(with_lengths(trees[i])+';\n')
            command=[str(EXE),'evaluate','--species-tree',str(shared/'species.nwk'),'--mapping',str(shared/'mapping.tsv'),
                '--gene-tree',str(tree),'--alignment',sample['alignment'],'--datatype','dna','--model','JC',
                '--parameter-mode','fixed','--reconciliation','DTL','--dtl-parameters',str(rates),'--root-support','off']
            result=subprocess.run(command,capture_output=True,text=True,timeout=60);assert result.returncode in [0,4],result.stderr
            record=json.loads(result.stdout);jsonschema.validate(record,schema)
            ll=record['scores']['log_reconciliation'];weights.append(-math.inf if ll is None else ll)
            zero+=ll is None;fixed+=1
        eta=Q(str(fit['eta']))
        # Direct exact-rational forward channel; no interpolation or native kernel.
        forward={h:dict(oracle.channel(h,eta)) for h in trees}
        K=np.array([[float(forward[h].get(g,Q(0))) for g in trees] for h in trees])
        scale=max(weights);w=np.exp(np.array(weights)-scale)
        j=int(fit['id'][1:]);independent=math.log(float((w@K@K)[j]))+scale
        delta=abs(independent-fit['log_reconciliation']);xmaximum=max(xmaximum,delta);assert delta<1e-7
        checks.append(dict(stratum=shared.name,target=fit['id'],independent_log_delta=delta))
    print('independently verified X2',shared.name,flush=True)
protocol=json.loads((x2/'protocol.json').read_text())
assert all(sha(p)==h for p,h in protocol['source_sha256'].items())
assert sha(ROOT/'.validation/dtlx-identifiability/aioi_x2_reference')==protocol['executable_sha256']
assert all(sha(x2/p)==h for p,h in json.loads((x2/'input-sha256.json').read_text()).items())
record=dict(status='passed',sequence_ablation_SciPy_checks=sequence_checks,sequence_ablation_RF_checks=rf_checks,
    sequence_ablation_max_delta=maximum,X2_fitted_rooted_profile_checks=len(checks),
    X2_fresh_native_DTL_weights=fixed,X2_explicit_zero_probabilities=zero,
    X2_independent_direct_convolution_max_delta=xmaximum,checks=checks)
(BASE/'verification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='checks'},indent=2))
