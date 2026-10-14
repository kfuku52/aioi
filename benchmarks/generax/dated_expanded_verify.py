"""Post-timing independent audit; exact inventories and RF on every output."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import dendropy
import jsonschema
from dendropy.calculate import treecompare
from fair_compare import engine,sha,digest
from dated_expanded_study import command

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--replay-per-size-method',type=int,default=2);p.add_argument('--replay-condition',default='correct');a=p.parse_args();root=a.directory.resolve();v=json.loads((root/'provenance.json').read_text());protocol=json.loads((root/'protocol.json').read_text());rows=json.loads((root/'results.json').read_text());datasets=json.loads((root/'datasets.json').read_text());assert len(rows)==len(datasets)*9 and len({(r['family'],r['condition'],r['method']) for r in rows})==len(rows)
 assert engine(a.aioi)==v['engine']
 for name,h in v['native_source'].items():assert sha(name)==h,name
 host_code='import sys,json;sys.path.insert(0,'+repr(str(Path(__file__).resolve().parent))+');from fair_compare import host;print(json.dumps(host()))'
 assert json.loads(subprocess.check_output([v['python'],'-c',host_code],text=True))==v['host']
 for name,h in json.loads((root/'input-sha256.json').read_text()).items():assert sha(root/name)==h,name
 checks=collections.Counter();schema=json.loads((Path(__file__).resolve().parents[2]/'schemas/run.schema.json').read_text());sample_counts=collections.Counter();max_replay=0.;replays=[];output=root/'verification';output.mkdir(exist_ok=True);controls={};max_control_error=0.
 for i,row in enumerate(rows):
  folder=Path(row['folder']);measurement=json.loads((folder/'measurement.json').read_text());assert all(row[k]==value for k,value in measurement.items());assert all(sha(folder/name)==h for name,h in measurement['inventory'].items());checks['inventories']+=1
  args,out=command(root,row,row['method'],a.aioi.resolve());assert args==measurement['command']==json.loads((folder/'command.json').read_text());key=digest(dict(engine=v['engine'],host=v['host'],scripts=v['scripts'],inputs=sha(root/'input-sha256.json'),command=args,wall_seconds=protocol['wall_seconds']));assert key==measurement['key'];checks['execution_keys']+=1
  err=(folder/'stderr.log').read_text();rss=re.search(r'([0-9]+)\s+maximum resident set size',err);assert rss and int(rss[1])==row['process_peak_rss_bytes'];checks['process_RSS']+=1
  if row['status'] not in ('success','partial'):
   assert row['metrics'] is None;continue
  assert row['finished_before_deadline'];record=json.loads((folder/'result.run.json').read_text());jsonschema.validate(record,schema);checks['schemas']+=1
  variant,model=row['method'].split('_');assert record['model']['reconciliation']==model;assert record['model']['parameter_mode']=='ml' and record['model']['criterion']=='ml';assert record['runtime']['threads']==1 and record['runtime']['species']==row['species'] and record['runtime']['sequences']==row['copies'];assert record['model']['dtl_mode']==('dated' if variant=='dated' else 'undated');assert record['model']['species_units']==('time' if variant=='dated' else 'substitutions');assert record['undated_branch_model']==('scaled' if variant=='scaled' else 'constant');assert math.isfinite(record['scores']['objective_value']);assert abs(record['final_reconciliation_log_difference'])<=1e-7;assert record['exit_code']==row['exit_code'];checks['native_model_contracts']+=1
  if variant=='scaled':
   weights=record['species_branch_weights'];tree=dendropy.Tree.get(path=str(root/row['path']/'substitutions.nwk'),schema='newick',rooting='force-rooted');nodes=list(tree.preorder_node_iter());lengths=[node.edge_length for node in nodes[1:]];mean=sum(lengths)/len(lengths);expected=[1.]+[x/mean for x in lengths];assert len(weights)==len(expected) and max(abs(x-y) for x,y in zip(weights,expected))<1e-10;checks['species_branch_weights']+=1
  invariant=(row['method'].startswith('undated_') or (row['method'].startswith('dated_') and row['condition'] in ('correct','species_speed','species_length_error')) or (row['method'].startswith('scaled_') and row['condition'] in ('correct','young_dates','old_dates')))
  if invariant:
   group=(row['family'],row['method']);fingerprint=(record['outputs']['gene_tree_newick'],record['model']['dtl_parameters'],record['model']['eta'],record['search']['evaluations'])
   if group in controls:
    earlier,score=controls[group];assert fingerprint==earlier,(row['family'],row['method'],row['condition']);error=abs(record['scores']['objective_value']-score);assert error<1e-10;max_control_error=max(error,max_control_error);checks['unused_input_invariance_pairs']+=1
   else:controls[group]=(fingerprint,record['scores']['objective_value'])
  count=record['search']['evaluations']+1+record['parameter_diagnostics']['diagnostic_evaluations'];assert count==row['evaluations']<=protocol['total_counted_ceiling'];checks['caps']+=1
  trace=[json.loads(x) for x in (folder/'result.search.jsonl').read_text().splitlines()];f=lambda x:-math.inf if x is None else x
  assert all(f(b['objective'])>=f(a['objective'])-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]));checks['traces']+=1
  assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
  if row['metrics'] is not None:
   truth=(root/row['path']).parent/'truth.nwk';tax=dendropy.TaxonNamespace();t=dendropy.Tree.get(path=str(truth),schema='newick',taxon_namespace=tax,rooting='force-rooted');g=dendropy.Tree.get(data=record['outputs']['gene_tree_newick'],schema='newick',taxon_namespace=tax,rooting='force-rooted');t.encode_bipartitions();g.encode_bipartitions();assert treecompare.symmetric_difference(t,g)==row['metrics']['rooted_rf'];checks['independent_rooted_RF']+=1
   partition=lambda z:min(tuple(sorted(x.taxon.label for x in child.leaf_iter())) for child in z.seed_node.child_node_iter());assert (partition(t)==partition(g))==row['metrics']['root_correct'];checks['independent_root']+=1
   t.is_rooted=g.is_rooted=False;t.encode_bipartitions();g.encode_bipartitions();assert treecompare.symmetric_difference(t,g)==row['metrics']['unrooted_rf'];checks['independent_unrooted_RF']+=1
  group=(row['species'],row['method']);is_control=row['condition']==a.replay_condition and sample_counts[group]<a.replay_per_size_method
  if is_control:
   sample_counts[group]+=1;gene=output/f'{i}.nwk';gene.write_text(record['outputs']['gene_tree_newick']);rates=output/f'{i}.rates.json';rates.write_text(json.dumps({k:record['model']['dtl_parameters'][k] for k in ('duplication','transfer','loss')}));replay=[str(a.aioi.resolve()),'evaluate']
   for name in ['--species-tree','--alignment','--mapping','--datatype','--model','--species-units','--reconciliation','--origin','--stem-length','--undated-branch-model']:
    if name in args:replay +=[name,args[args.index(name)+1]]
   replay +=['--gene-tree',str(gene),'--dtl-parameters',str(rates),'--parameter-mode','fixed','--root-support','off']
   if record['model']['reconciliation']=='DTLX':replay +=['--x-rate','fixed:'+str(record['model']['eta'])]
   completed=subprocess.run(replay,capture_output=True,text=True,timeout=60);assert completed.returncode==0,(row['family'],completed.stderr);other=json.loads(completed.stdout);error=abs(other['scores']['objective_value']-record['scores']['objective_value']);assert error<1e-7;max_replay=max(max_replay,error);checks['fixed_final_replay_samples']+=1;replays.append(dict(family=row['family'],method=row['method'],species=row['species'],joint_error=error));(output/f'{i}.replay.json').write_text(completed.stdout)
 result=dict(status='passed',scheduled=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),checks=dict(checks),replay_scope=f'first{a.replay_per_size_method} emitted {a.replay_condition} outputs per species/method by fixed input order; samples, not all-output likelihood audit',max_replay_error=max_replay,max_unused_input_invariance_error=max_control_error,replays=replays,verifier_sha256=sha(__file__))
 (root/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
