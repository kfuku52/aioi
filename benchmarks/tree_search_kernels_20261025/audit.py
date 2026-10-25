#!/usr/bin/env python3
"""Post-timing exact inventories, independent RF/JC and native final-state replay."""
import argparse,collections,json,os,subprocess,sys,time
from pathlib import Path
assert os.environ.get("AIOI_ROUND2_LOCK_HELD")=="1", "Use run_serial.py"
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
from conditions_verify import independent_sequence
import dendropy
from dendropy.calculate import treecompare
def rf(truth,tree,rooted):
 ns=dendropy.TaxonNamespace();kw=dict(schema="newick",taxon_namespace=ns,preserve_underscores=True,rooting="force-rooted" if rooted else "force-unrooted")
 a,b=[dendropy.Tree.get(path=str(v),**kw) for v in (truth,tree)]
 return treecompare.symmetric_difference(a,b)
import jsonschema
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();work=o.directory/'verification';work.mkdir(exist_ok=False)
protocol=f.read(o.directory/'protocol.json');rows=f.read(o.directory/'results.json');data={d['id']:d for d in protocol['datasets']};checks=collections.Counter();maximum=dict(independent_JC=0.,fresh_state=0.)
assert len(rows)==len(data)*5*protocol['config']['repetitions']
assert len({(r['dataset'],r['method'],r['repetition']) for r in rows})==len(rows)
for engine in protocol['engines'].values():assert f.engine(Path(engine['path']))==engine
schema=f.read(o.source/'schemas/run.schema.json');cache={}
for row in rows:
 d=data[row['dataset']];engine=protocol['engines'][row['method'].split('_')[0]]
 if row['status'] in ['missing','unavailable','cache-error']:continue
 key=f.identity(d,row['method'],engine,protocol['config'],protocol['host'],row['repetition']);assert f.digest(key)==row['key']
 entry=f.cached(Path(row['folder']),key);checks['exact_keys_complete_inventories']+=1
 assert entry['measurement']['status']==row['status'] or row['status']=='late-output'
 if row['status'] not in ['success','partial']:continue
 folder=Path(row['folder']);tree=Path(row['tree_path']);assert f.sha(tree)==row['tree_sha256']
 for rooted,field in [(True,'rooted_rf'),(False,'unrooted_rf')]:assert rf(d['paths']['truth'],tree,rooted)==row['metrics'][field];checks['independent_RF']+=1
 f.outputs(folder,row['method'],protocol['config'],d['model'])
 if not row['method'].startswith('aioi'):checks['GeneRax_model_rate_contract']+=1;continue
 record=f.read(folder/'aioi.run.json');jsonschema.validate(record,schema);trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()]
 assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]))
 assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
 assert abs(record['final_reconciliation_log_difference'])<1e-7
 assert record['search']['evaluations']+1+(record['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)==row['counted_evaluations']<=protocol['config']['aioi_total_cap'];checks['native_schema_budget_trace_final_DTL']+=1
 token=(f.sha(d['paths']['alignment']),f.sha(tree))
 if token not in cache:
  cache[token]=independent_sequence(record,tree)
 error=abs(cache[token]-record['scores']['log_sequence']);assert error<1e-7;maximum['independent_JC']=max(maximum['independent_JC'],error);checks['independent_JC']+=1
 model=record['model'];rates=work/(row['key']+'-rates.json');f.dump(rates,{k:model['dtl_parameters'][k] for k in ['duplication','transfer','loss']})
 argv=[engine['path'],'evaluate','--parameter-mode','fixed','--datatype','dna','--model','JC','--species-tree',d['paths']['species'],'--gene-tree',str(tree),'--alignment',d['paths']['alignment'],'--mapping',d['paths']['mapping'],'--reconciliation',model['reconciliation'],'--dtl-parameters',str(rates),'--origin',model['origin']['mode'],'--ascertainment',model['ascertainment']]
 if model['reconciliation']=='DTLX':argv+=['--x-rate','fixed:'+format(model['eta'],'.17g')]
 start=time.monotonic();r=subprocess.run(argv,capture_output=True,text=True,timeout=60);stem=work/row['key'];stem.with_suffix('.stdout.json').write_text(r.stdout);stem.with_suffix('.stderr.txt').write_text(r.stderr)
 receipt=dict(argv=argv,exit_code=r.returncode,wall_seconds=time.monotonic()-start,independent_JC_error=error);f.dump(stem.with_suffix('.receipt.json'),receipt);assert r.returncode==0
 fresh=json.loads(r.stdout);jsonschema.validate(fresh,schema)
 errors={k:abs(fresh['scores'][k]-record['scores'][k]) for k in ['log_sequence','log_reconciliation','objective_value']};assert max(errors.values())<1e-7;maximum['fresh_state']=max(maximum['fresh_state'],*errors.values());receipt['fresh_state_errors']=errors;f.dump(stem.with_suffix('.receipt.json'),receipt);checks['fresh_fixed_state']+=1
bundle=ROOT/'aioi_codex_spec_v0.3.0';manifest=f.read(bundle/'manifest_sha256.json')
for name,digest in manifest['files'].items():assert f.sha(bundle/name)==digest
checks['original_bundle_files']=len(manifest['files']);f.dump(o.directory/'verification-inventory.json',f.inventory(work))
result=dict(status='pass',rows=len(rows),datasets=len(data),families=len({d['family'] for d in data.values()}),statuses=dict(collections.Counter(r['status'] for r in rows)),reused=sum(r['reused'] for r in rows),checks=dict(checks),maximum_absolute_errors=maximum,audit_sha256=f.sha(__file__),sequence_helper_sha256=f.sha(ROOT/'benchmarks/generax/conditions_verify.py'),inventory_sha256=f.sha(o.directory/'verification-inventory.json'));f.dump(o.output,result);print(json.dumps(result,indent=2))
