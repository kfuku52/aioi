"""Post-timing replay and independent RF audit of dated-exposure-pilot-v1."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import subprocess
import dendropy
import jsonschema
from dendropy.calculate import treecompare
from fair_compare import sha, engine, host, digest

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);a=p.parse_args();root=a.directory.resolve();provenance=json.loads((root/'provenance.json').read_text());protocol=json.loads((root/'protocol.json').read_text());rows=json.loads((root/'results.json').read_text());data=json.loads((root/'datasets.json').read_text());assert len(rows)==len(data)*len(protocol['methods'])
 assert engine(a.aioi)==provenance['engine']
 # Collector AST hashes include Python-version fields. Check the frozen primary
 # interpreter instead of equating Python3.12 audit ASTs with Python3.9 timing ASTs.
 source=Path(__file__).resolve().parent
 primary_code='import sys,json;sys.path.insert(0,'+repr(str(source))+');from fair_compare import host;print(json.dumps(host()))'
 primary_host=json.loads(subprocess.check_output(['/usr/bin/python3','-c',primary_code],text=True))
 assert primary_host==provenance['host']
 for path,h in json.loads((root/'input-sha256.json').read_text()).items():assert sha(root/path)==h,path
 schema=json.loads((Path(__file__).resolve().parents[2]/'schemas/run.schema.json').read_text())
 checks=collections.Counter();max_joint=0.;max_rec=0.;verify=root/'verification';verify.mkdir(exist_ok=True)
 for i,row in enumerate(rows):
  folder=Path(row['folder']);r=json.loads((folder/'result-record.json').read_text());assert all(sha(folder/p)==h for p,h in r['inventory'].items());checks['output_inventories']+=1
  key=digest(dict(engine=provenance['engine'],host=provenance['host'],runner=provenance['runner_sha256'],command=r['command'],inputs=sha(root/'input-sha256.json'),deadline=protocol['budget_seconds']));assert key==r['execution_key'];checks['exact_execution_keys']+=1
  if row['status'] not in ('success','partial'):continue
  record=json.loads((folder/'result.run.json').read_text());jsonschema.validate(record,schema);checks['native_schema']+=1;assert record['runtime']['threads']==1
  count=record['search']['evaluations']+record['parameter_diagnostics']['diagnostic_evaluations']+1;assert count==row['evaluations']<=protocol['total_trial_ceiling'];checks['shared_cap']+=1
  value=lambda x:-math.inf if x is None else x
  trace=[json.loads(x) for x in (folder/'result.search.jsonl').read_text().splitlines()];assert all(value(b['objective'])>=value(a['objective'])-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]));checks['monotone_trace']+=1
  gene=verify/f'{i}.nwk';gene.write_text(record['outputs']['gene_tree_newick']);rates=verify/f'{i}.rates.json';rates.write_text(json.dumps({k:record['model']['dtl_parameters'][k] for k in ('duplication','transfer','loss')}))
  args=[str(a.aioi.resolve()),'evaluate'];command=r['command']
  for name in ('--species-tree','--alignment','--mapping','--datatype','--model','--species-units','--origin','--stem-length','--undated-branch-model','--reconciliation'):
   if name in command:args.extend([name,command[command.index(name)+1]])
  args.extend(['--gene-tree',str(gene),'--parameter-mode','fixed','--dtl-parameters',str(rates),'--root-support','off'])
  if record['model']['reconciliation']=='DTLX':args.extend(['--x-rate','fixed:'+str(record['model']['eta'])])
  completed=subprocess.run(args,capture_output=True,text=True);assert completed.returncode==0,(row['method'],completed.stderr);replayed=json.loads(completed.stdout)
  joint=abs(replayed['scores']['objective_value']-record['scores']['objective_value']);rec=abs(replayed['scores']['log_reconciliation']-record['scores']['log_reconciliation']);max_joint=max(max_joint,joint);max_rec=max(max_rec,rec);assert joint<1e-7 and rec<1e-7,(row['method'],joint,rec);checks['fixed_final_score_replays']+=1
  (verify/f'{i}.replay.json').write_text(completed.stdout)
  if row['metrics'] is None:continue
  truth=(root/row['path']).parent/'truth.nwk';tax=dendropy.TaxonNamespace();t=dendropy.Tree.get(path=str(truth),schema='newick',taxon_namespace=tax,rooting='force-rooted');g=dendropy.Tree.get(data=record['outputs']['gene_tree_newick'],schema='newick',taxon_namespace=tax,rooting='force-rooted')
  t.encode_bipartitions();g.encode_bipartitions();assert treecompare.symmetric_difference(t,g)==row['metrics']['rooted_rf'];checks['independent_rooted_RF']+=1
  def root_partition(tree):
   sets=[tuple(sorted(x.taxon.label for x in c.leaf_iter())) for c in tree.seed_node.child_node_iter()];return min(sets)
  assert (root_partition(t)==root_partition(g))==row['metrics']['root_correct'];checks['independent_root_correctness']+=1
  t.is_rooted=g.is_rooted=False;t.encode_bipartitions();g.encode_bipartitions();assert treecompare.symmetric_difference(t,g)==row['metrics']['unrooted_rf'];checks['independent_unrooted_RF']+=1
 result=dict(status='passed',scheduled_runs=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),checks=dict(checks),max_joint_replay_error=max_joint,max_reconciliation_replay_error=max_rec,source_sha256=sha(__file__),limits='RF/root and native fixed final score replay; not event history accuracy, global ML certification or independent continuous DTL oracle')
 (root/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
