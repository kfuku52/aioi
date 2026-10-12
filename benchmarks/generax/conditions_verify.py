"""Independent RF/SciPy pruning, fixed output scores and external-candidate checks."""
import argparse,hashlib,json,subprocess
from collections import Counter
from pathlib import Path
import dendropy,jsonschema,numpy as np
from dendropy.calculate import treecompare
from scipy.linalg import expm
from scipy.special import gammainc,logsumexp
from scipy.stats import gamma
from trees import parse
from conditions_metrics import metrics


def independent_sequence(record,tree):
    m=record['model'];pi=np.array(m['frequencies']);exchange=np.array(m['exchangeabilities'])
    if m['substitution'].split('+')[0]=='JC':pi=np.full(4,.25);exchange=np.ones(6)
    if m['substitution'].split('+')[0]=='HKY':exchange=np.array([1,m['kappa'],1,1,m['kappa'],1])
    Q=np.zeros((4,4));k=0
    for i in range(4):
        for j in range(i+1,4):Q[i,j]=exchange[k]*pi[j];Q[j,i]=exchange[k]*pi[i];k+=1
    np.fill_diagonal(Q,-Q.sum(axis=1));Q/=-(pi@np.diag(Q))
    rates=np.array([1.]);weights=np.array([1.])
    if '+G' in m['substitution']:
        categories=len(m['category_weights']);alpha=m['gamma_shape']
        boundaries=gamma.ppf(np.arange(categories+1)/categories,alpha,scale=1/alpha)
        rates=categories*np.diff(gammainc(alpha+1,alpha*boundaries));weights=np.full(categories,1/categories)
    assert m['invariant_fraction']==0,'This stress protocol has no +I'
    sequences={};name=None
    for line in Path(record['inputs']['alignment']['path']).read_text().splitlines():
        if line.startswith('>'):name=line[1:];sequences[name]=''
        else:sequences[name]+=line.strip()
    nodes,root=parse(Path(tree).read_text());labels=sorted(sequences)
    patterns=Counter(zip(*(sequences[label] for label in labels)));pattern_weights=np.array(list(patterns.values()))
    states=np.array([["ACGT".index(x) for x in p] for p in patterns]);tip_index={label:i for i,label in enumerate(labels)}
    values=[]
    for rate in rates:
        partials={};scales={}
        def visit(i):
            n=nodes[i]
            if not n['children']:
                partials[i]=np.eye(4)[states[:,tip_index[n['label']]]];scales[i]=np.zeros(len(patterns));return
            partial=np.ones((len(patterns),4));scale=np.zeros(len(patterns))
            for c in n['children']:
                visit(c);partial*=partials[c]@expm(Q*(nodes[c]['length']*rate)).T;scale+=scales[c]
            normal=partial.sum(axis=1);assert np.all(normal>0)
            partials[i]=partial/normal[:,None];scales[i]=scale+np.log(normal)
        visit(root);values.append(np.log(partials[root]@pi)+scales[root])
    return float(pattern_weights@logsumexp(np.array(values)+np.log(weights)[:,None],axis=0))


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True)
    o=p.parse_args();base=o.directory.resolve();exe=o.aioi.resolve();rows=json.loads((base/'results.json').read_text())
    datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())};work=base/'verification';work.mkdir(exist_ok=True)
    schema=json.loads(Path('schemas/run.schema.json').read_text());cross=[];independent=[];checks=0;fixed=0;maximum=0
    assert all(hashlib.sha256((base/f).read_bytes()).hexdigest()==h for f,h in json.loads((base/'input-sha256.json').read_text()).items())
    def evaluate(record,tree,allow_zero=False):
        m=record['model'];inputs=record['inputs']
        (work/'rates.json').write_text(json.dumps({k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']})+'\n')
        command=[str(exe),'evaluate','--parameter-mode','fixed','--datatype','dna','--model',m['substitution'],
                 '--species-tree',inputs['species_tree']['path'],'--gene-tree',str(tree),'--alignment',inputs['alignment']['path'],
                 '--mapping',inputs['mapping']['path'],'--species-units','topology','--dtl-mode','undated','--reconciliation',m['reconciliation'],
                 '--origin',m['origin']['mode'],'--ascertainment',m['ascertainment'],'--dtl-parameters',str(work/'rates.json')]
        if not m['substitution'].startswith('JC'):
            command+=['--frequencies',','.join(format(x,'.17g') for x in m['frequencies'])]
        if m['substitution'].startswith('GTR'):
            command+=['--exchangeabilities',','.join(format(x,'.17g') for x in m['exchangeabilities'])]
        if m['substitution'].startswith('HKY'):command+=['--kappa',format(m['kappa'],'.17g')]
        if '+G' in m['substitution']:command+=['--gamma-shape',format(m['gamma_shape'],'.17g')]
        if '+I' in m['substitution']:command+=['--invariant-fraction',format(m['invariant_fraction'],'.17g')]
        if inputs['species_quality']:command+=['--species-quality',inputs['species_quality']['path']]
        if m['reconciliation']=='DTLX':command+=['--x-rate',f'fixed:{m["eta"]:.17g}']
        result=subprocess.run(command,capture_output=True,text=True,timeout=60)
        if result.returncode not in ([0,4] if allow_zero else [0]):raise RuntimeError((command,result.stderr,result.returncode))
        fresh=json.loads(result.stdout);jsonschema.validate(fresh,schema)
        if result.returncode==4:
            assert not fresh['scores']['feasible'] and fresh['scores']['log_reconciliation'] is None and fresh['scores']['log_sequence'] is not None
        return fresh
    for row in rows:
        if 'metrics' not in row:continue
        d=datasets[row['dataset']];truth=Path(d['truth']).read_text();text=Path(row['tree_path']).read_text()
        assert hashlib.sha256(text.encode()).hexdigest()==row['tree_sha256']
        assert metrics(parse(truth),parse(text))==row['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(data=truth,**kw);b=dendropy.Tree.get(data=text,**kw);a.encode_bipartitions();b.encode_bipartitions()
            assert treecompare.symmetric_difference(a,b)==row['metrics'][key];checks+=1
        if row['method'].startswith('aioi'):
            out=Path(row['output_directory']);record=json.loads((out/'aioi.run.json').read_text());jsonschema.validate(record,schema)
            fresh=evaluate(record,row['tree_path']);fixed+=1
            for field in ['log_sequence','log_reconciliation','objective_value']:
                delta=abs(fresh['scores'][field]-record['scores'][field]);maximum=max(maximum,delta);assert delta<1e-7
            trace=[json.loads(x)['objective'] for x in (out/'aioi.search.jsonl').read_text().splitlines()]
            assert all(y>=x-1e-8 for x,y in zip(trace,trace[1:]));assert abs(trace[-1]-record['scores']['objective_value'])<1e-7
            if row['repetition']==0:
                own_sequence=independent_sequence(record,row['tree_path']);delta=own_sequence-record['scores']['log_sequence']
                assert abs(delta)<2e-6,(row['dataset'],row['method'],delta)
                independent.append(dict(dataset=row['dataset'],method=row['method'],sequence_delta=delta))
                if row['method']=='aioi':
                    external=[x for x in rows if x['dataset']==row['dataset'] and x['repetition']==0 and x['method']=='GeneRax' and 'metrics' in x]
                    for source,tree in [('truth',d['truth'])]+[('GeneRax',x['tree_path']) for x in external]:
                        f=evaluate(record,tree,True)
                        cross.append(dict(dataset=row['dataset'],source=source,feasible=f['scores']['feasible'],
                            fixed_final_parameters=True,other_minus_own=f['scores']['objective_value']-record['scores']['objective_value'] if f['scores']['feasible'] else None,
                            zero_probability_meaning=None if f['scores']['feasible'] else 'log reconciliation = -infinity'))
        print(row['dataset'],row['method'],row['repetition'],'verified',flush=True)
    keys={(r['dataset'],r['method']) for r in rows}
    deterministic=all(len({r['tree_sha256'] for r in rows if (r['dataset'],r['method'])==k and 'tree_sha256' in r})<=1 for k in keys)
    provenance=json.loads((base/'provenance.json').read_text());binary_checks={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in provenance['executables_and_libraries_sha256'].items()}
    native_checks={f:hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in provenance['source_sha256'].items() if f.startswith(('src/','include/','cmake/')) or f=='CMakeLists.txt'}
    manifest=json.loads(Path('aioi_codex_spec_v0.3.0/manifest_sha256.json').read_text())
    spec_checks={f:hashlib.sha256((Path('aioi_codex_spec_v0.3.0')/f).read_bytes()).hexdigest()==h for f,h in manifest['files'].items()}
    assert all(binary_checks.values()) and all(native_checks.values()) and all(spec_checks.values())
    result=dict(inputs_unchanged=True,binaries_unchanged=binary_checks,native_source_unchanged=native_checks,original_spec_unchanged=spec_checks,
                independent_RF_comparisons=checks,fixed_parameter_reevaluations=fixed,maximum_score_delta=maximum,
                independent_SciPy_sequence_checks=len(independent),maximum_SciPy_sequence_delta=max(abs(x['sequence_delta']) for x in independent),
                schemas_valid=True,traces_monotone=True,repeated_tree_bytes_identical=deterministic,
                cross_candidates=len(cross),cross_zero_probability=sum(not x['feasible'] for x in cross),
                better_GeneRax_candidates=sum(x['source']=='GeneRax' and x['feasible'] and x['other_minus_own']>1e-6 for x in cross))
    (base/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(base/'cross-scores.json').write_text(json.dumps(cross,indent=2)+'\n')
    (base/'independent-sequence.json').write_text(json.dumps(independent,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
