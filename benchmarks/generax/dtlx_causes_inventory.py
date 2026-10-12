"""Posthoc cause diagnosis; original heldout inputs/results stay immutable."""
import hashlib,importlib.util,json
from collections import Counter,defaultdict
from fractions import Fraction as Q
from pathlib import Path
from trees import parse,summary
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout');out=Path('benchmarks/results/dtlx-cause-diagnostics')
r=json.loads((base/'results.json').read_text());datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())};dtl={x['dataset']:x for x in r if x['method']=='DTL'};X=[x for x in r if x['method']=='DTLX'];changes=[]
for x in X:
    a=dtl[x['dataset']];p=a['estimated_model']['dtl_parameters']['transfer'];q=x['estimated_model']['dtl_parameters']['transfer'];delta={k:x['scores'][k]-a['scores'][k] for k in ['log_sequence','log_reconciliation','objective_value']}
    changes.append(dict(dataset=x['dataset'],family=x['family'],suite=x['suite'],eta_true=x['eta_true'],eta_estimate=x['estimated_model']['eta'],sites=x['sites'],RF_delta=x['metrics']['unrooted_rf_normalized']-a['metrics']['unrooted_rf_normalized'],DTL_T=p,X_T=q,T_transition=('positive_to_zero' if p>=1e-5 and q<1e-5 else 'zero_to_positive' if p<1e-5 and q>=1e-5 else 'same_zero_status'),score_delta=delta))
spec=importlib.util.spec_from_file_location('x1',Path('reference/verify_x1_channel.py'));oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def tree(text):
    nodes,root=parse(text)
    def visit(i):return nodes[i]['label'] if not nodes[i]['children'] else oracle.node(*(visit(c) for c in nodes[i]['children']))
    return visit(root)
def induced_species(folder):
    lines=(folder/'mapping.tsv').read_text().splitlines()[1:];mapping={s:g for g,s in (line.split('\t') for line in lines)};assert len(mapping)==len(lines)
    nodes,root=parse((folder/'species.nwk').read_text())
    def visit(i):
        if not nodes[i]['children']:return mapping.get(nodes[i]['label'])
        children=[t for t in (visit(c) for c in nodes[i]['children']) if t is not None]
        return None if not children else children[0] if len(children)==1 else oracle.node(*children)
    return visit(root)
def polynomial(h,g):
    degree=len(oracle.tips(h))-2
    xs=[Q(i,degree) for i in range(degree+1)] if degree else [Q(0)]
    ys=[dict(oracle.channel(h,x)).get(g,Q(0)) for x in xs]
    matrix=[[x**j for j in range(degree+1)]+[y] for x,y in zip(xs,ys)]
    for col in range(degree+1):
        pivot=next(i for i in range(col,degree+1) if matrix[i][col]);matrix[col],matrix[pivot]=matrix[pivot],matrix[col];v=matrix[col][col];matrix[col]=[x/v for x in matrix[col]]
        for i in range(degree+1):
            if i!=col:
                factor=matrix[i][col];matrix[i]=[a-factor*b for a,b in zip(matrix[i],matrix[col])]
    coeffs=[row[-1] for row in matrix];return [str(x) for x in coeffs]
channel=[]
for key in ['x1-06-s8-eta0.05-n100-NJ','x1-06-s8-eta0.2-n100-NJ','x1-06-s8-eta0.5-n100-NJ','msc-N0.5-01-etaNone-n100-NJ']:
    d=datasets[key];x=next(x for x in X if x['dataset']==key);h=induced_species(Path(d['directory']));g=tree(Path(x['tree_path']).read_text());truth=tree(Path(d['truth']).read_text());eta=Q(1,3) if key.startswith('x1') else Q(2,3)
    distribution=dict(oracle.channel(h,eta));channel.append(dict(dataset=key,species_induced_tree=oracle.key(h),returned_tree=oracle.key(g),true_tree=oracle.key(truth),channel_probability_returned=str(distribution.get(g,Q(0))),channel_probability_truth=str(distribution.get(truth,Q(0))),polynomial_returned=polynomial(h,g),polynomial_truth=polynomial(h,truth),degree_bound=len(oracle.tips(h))-2,eta_probe=str(eta),support=len(distribution),probability_sum=str(sum(distribution.values()))))
unique=[]
for family in sorted({d['family'] for d in datasets.values() if d['suite']=='X1'}):
    folder=Path(next(d['directory'] for d in datasets.values() if d['family']==family));nodes,root=parse((folder/'latent-H.nwk').read_text())
    for eta in [.05,.2,.5]:
        c=json.loads((folder/f'eta-{eta}.x1.json').read_text());unique.append(dict(family=family,eta=eta,blocks=len(c['blocks']),root_blocks=sum(b['u']==root for b in c['blocks']),unrooted_changed=c['H_vs_G']['unrooted_rf']>0,root_changed=not c['H_vs_G']['root_correct']))
# H ids in block traces are original event ids, not parsed Newick node ids.
# Locate root by the first surviving observed event, using x1-generation trace
# only for root-change metric; do not infer event-id root blocks from Newick ids.
for c in unique:c.pop('root_blocks')
ceiling={}
for sites in [100,500,2000]:
    a=[x for x in r if x['method']=='DTL' and x['suite']=='X1' and x['sites']==sites];ceiling[str(sites)]=dict(inputs=len(a),perfect_unrooted=sum(x['metrics']['unrooted_rf']==0 for x in a),mean_RF=sum(x['metrics']['unrooted_rf_normalized'] for x in a)/len(a))
result=dict(primary_pairs=len(X),changes=changes,paired_T_transitions=dict(Counter(c['T_transition'] for c in changes if c['suite']=='X1')),six_case_channel=channel,positive_eta_draws=len(unique),positive_eta_draws_with_unrooted_change=sum(c['unrooted_changed'] for c in unique),positive_eta_draws_without_blocks=sum(c['blocks']==0 for c in unique),positive_eta_draws_root_change=sum(c['root_changed'] for c in unique),draws=unique,baseline_ceiling=ceiling)
dump(out/'inventory.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['changes','draws']},indent=2))
