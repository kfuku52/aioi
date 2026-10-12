"""Frozen CLI cross scores, eta slices and root conditional weights."""
import argparse,hashlib,json,math,subprocess
from pathlib import Path
import numpy as np
from trees import parse,summary,canonical_split
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout').resolve();out=Path('benchmarks/results/dtlx-cause-diagnostics').resolve();exe=Path('install-dtlx/bin/aioi').resolve();rows=json.loads((base/'results.json').read_text());data={d['id']:d for d in json.loads((base/'datasets.json').read_text())}

def evaluate(d,tree,p,eta,folder,name):
 folder.mkdir(parents=True,exist_ok=True);rates=folder/'rates.json'
 if not rates.exists():dump(rates,p)
 else:assert json.loads(rates.read_text())==p
 command=[str(exe),'evaluate','--parameter-mode','fixed','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',str(tree),'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--datatype','dna','--model','JC','--reconciliation','DTLX','--x-rate',f'fixed:{eta:.17g}','--dtl-parameters',str(rates),'--dtl-mode','undated','--species-units','topology','--origin','uniform','--ascertainment','at-least-one']
 p=subprocess.run(command,capture_output=True,text=True);assert p.returncode in [0,4],(command,p.stderr)
 record=json.loads(p.stdout);(folder/(name+'.json')).write_text(p.stdout);dump(folder/(name+'.command.json'),command);return record

def length_tree(text):
 nodes,root=parse(text)
 def visit(i,isroot=False):return (nodes[i]['label'] if not nodes[i]['children'] else '('+','.join(visit(c) for c in nodes[i]['children'])+')')+(';' if isroot else ':0.1')
 return visit(root,True)

def reroots(text):
 nodes,root=parse(text);adj={i:{} for i in range(len(nodes))}
 for i,n in enumerate(nodes):
  for c in n['children']:adj[i][c]=adj[c][i]=nodes[c]['length']
 a,b=nodes[root]['children'];length=adj[root][a]+adj[root][b];del adj[a][root];del adj[b][root];del adj[root];adj[a][b]=adj[b][a]=length
 def visit(i,parent,length):
  cs=[j for j in adj[i] if j!=parent]
  return (nodes[i]['label'] if not cs else '('+','.join(visit(j,i,adj[i][j]) for j in cs)+')')+':'+format(length,'.17g')
 return ['('+visit(a,b,length/2)+','+visit(b,a,length/2)+');' for a in adj for b,length in adj[a].items() if a<b]

def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['factor','slices','roots']);o=p.parse_args()
 if o.mode=='factor':
  inventory=json.loads((out/'inventory.json').read_text());results=[]
  for item in inventory['six_case_channel']:
   key=item['dataset'];d=data[key];x=next(r for r in rows if r['dataset']==key and r['method']=='DTLX');parameters={k:x['estimated_model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']};folder=out/'factor'/key;folder.mkdir(parents=True,exist_ok=True)
   h=folder/'induced.nwk';h.write_text(length_tree(item['species_induced_tree']+';')+'\n');eta=x['estimated_model']['eta'];raw=evaluate(d,h,parameters,0,folder,'H');found=evaluate(d,Path(x['tree_path']),parameters,eta,folder,'X');truth=evaluate(d,Path(d['truth']),parameters,eta,folder,'truth')
   coefficients=[float(__import__('fractions').Fraction(c)) for c in item['polynomial_returned']];q=sum(c*eta**i for i,c in enumerate(coefficients));predicted=raw['scores']['log_reconciliation']+math.log(q);delta=found['scores']['log_reconciliation']-predicted;assert abs(delta)<1e-8
   results.append(dict(dataset=key,parameters=parameters,eta=eta,induced_H_log_reconciliation=raw['scores']['log_reconciliation'],channel_probability=q,returned_log_reconciliation=found['scores']['log_reconciliation'],factorization_delta=delta,true_G_feasible_at_returned_parameters=truth['scores']['feasible'],true_G_sequence=truth['scores']['log_sequence']))
  dump(out/'factorization.json',results);print(json.dumps(results,indent=2));return
 if o.mode=='slices':
  results=[]
  for index,r in enumerate(x for x in rows if x['method']=='DTL'):
   d=data[r['dataset']];parameters={k:r['estimated_model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']};folder=out/'eta-slices'/r['dataset'];points=[]
   for eta in [0,.0001,.05,.2,.5,1]:
    f=evaluate(d,Path(r['tree_path']),parameters,eta,folder,'eta-'+str(eta));points.append(dict(eta=eta,log_reconciliation=f['scores']['log_reconciliation']))
   values=[p for p in points if p['log_reconciliation'] is not None];best=max(values,key=lambda p:p['log_reconciliation']);slope=(points[1]['log_reconciliation']-points[0]['log_reconciliation'])/.0001
   assert abs(points[0]['log_reconciliation']-r['scores']['log_reconciliation'])<1e-7
   results.append(dict(dataset=r['dataset'],family=r['family'],suite=r['suite'],sites=r['sites'],eta_true=r['eta_true'],right_slope_fixed_DTL_parameters=slope,best_eta_on_grid=best['eta'],grid_gain=best['log_reconciliation']-points[0]['log_reconciliation'],points=points))
   if index%25==0:print('eta slices',index,flush=True)
  dump(out/'eta-slices.json',results);return
 results=[];seen=set()
 for r in (r for r in rows if r['method']=='DTL' and r['suite']=='X1'):
  d=data[r['dataset']];pair=(r['family'],r['eta_true'])
  if pair in seen:continue
  seen.add(pair);folder=out/'roots'/f'{r["family"]}-eta{r["eta_true"]}';folder.mkdir(parents=True,exist_ok=True);truth=Path(d['truth']).read_text();signature=summary(parse(truth))[3];records=[]
  for i,text in enumerate(reroots(truth)):
   tree=folder/f'root-{i}.nwk';tree.write_text(text+'\n');f=evaluate(d,tree,dict(duplication=.12,transfer=.06,loss=.2),r['eta_true'],folder,f'root-{i}');records.append(dict(root=i,log_reconciliation=f['scores']['log_reconciliation'],log_sequence=f['scores']['log_sequence'],true_root=summary(parse(text))[3]==signature))
  assert sum(v['true_root'] for v in records)==1;finite=[v for v in records if v['log_reconciliation'] is not None];peak=max(v['log_reconciliation'] for v in finite);z=sum(math.exp(v['log_reconciliation']-peak) for v in finite)
  for v in records:v['conditional_root_weight']=math.exp(v['log_reconciliation']-peak)/z if v['log_reconciliation'] is not None else 0
  true=next(v for v in records if v['true_root']);entropy=-sum(v['conditional_root_weight']*math.log(v['conditional_root_weight']) for v in records if v['conditional_root_weight']>0)
  spread=max(v['log_sequence'] for v in records)-min(v['log_sequence'] for v in records);assert spread<1e-7
  results.append(dict(family=r['family'],eta=r['eta_true'],root_positions=len(records),true_root_weight=true['conditional_root_weight'],true_root_rank=1+sum(v['conditional_root_weight']>true['conditional_root_weight']+1e-12 for v in records),known_parameter_MAP_root_correct=true['log_reconciliation']>=peak-1e-10,conditional_entropy=entropy,normalized_entropy=entropy/math.log(len(records)),sequence_reroot_spread=spread,roots=records,kind='conditional root distribution at generating rates and eta, given the true unrooted topology. No fitted-parameter posterior.'))
  print(r['family'],r['eta_true'],'root weights',flush=True)
 dump(out/'root-weights.json',results)

if __name__=='__main__':main()
