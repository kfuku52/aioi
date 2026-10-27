"""Audit raw inventories, schemas, scientific equality, memory and delivery receipts."""
import argparse,collections,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);p.add_argument('--panel',action='append');p.add_argument('--probe-epoch',default='');o=p.parse_args();DATA=o.data_root.resolve();BASE=o.directory.resolve()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
sys.path[:0]=[str(DATA/'benchmarks/generax'),str(DATA/'.bench-deps/dtlx-python'),str(DATA/'.bench-deps/python')]
import fair_compare as f
import jsonschema
from conditions_verify import independent_sequence
validator=jsonschema.Draft202012Validator(f.read(ROOT/'schemas/run.schema.json'));checks=collections.Counter();panels={}
def scientific(doc):
 doc=json.loads(json.dumps(doc))
 for key in ['arguments','git_commit','memory']:doc.pop(key,None)
 for key in ['seconds','peak_rss_bytes','backend']:doc.get('runtime',{}).pop(key,None)
 for key in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:doc.get('solver',{}).pop(key,None)
 param=doc.get('parameter_diagnostics')
 if param:
  for key in list(param):
   if (key.startswith('DTL_') and 'cache' in key) or key in ['DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses','DTL_rate_backend_hits','DTL_rate_score_entry_limit']:param.pop(key)
 def clean(x):
  if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k!='software_version'}
  if isinstance(x,list):return list(map(clean,x))
  return x
 return clean(doc)
for panel,planned in [('dna-default',112),('dna-auto',112),('aa',16),('prefix',12),('large',4)]:
 if o.panel and panel not in o.panel:continue
 out=BASE/('timing-'+panel);rows=f.read(out/'attempts.json');assert len(rows)==planned
 protocol=f.read(out/'protocol.json')
 for engine in protocol['engines'].values():assert f.engine(Path(engine['path']))==engine
 for row in rows:
  folder=Path(row['measurement']['folder']);assert f.inventory(folder)==row['inventory'];checks['inventory']+=1
  assert row['status']==('partial' if panel=='prefix' else 'success'),row
  doc=f.read(folder/'aioi.run.json');validator.validate(doc);checks['schema']+=1
  assert doc['scores']==row['scores'] and doc['search']==row['search']
  if row['memory']:
   m=doc['memory'];assert row['memory']==m and m['planned_peak_bytes']<=m['limit_bytes'] and row['measurement']['process_peak_rss_bytes']<=m['limit_bytes']
   assert 0<m['site_block_patterns']<=m['patterns'] and m['site_streaming']==(m['site_block_patterns']<m['patterns']) and not m['hard_rss_enforcement'];checks['memory']+=1
  if panel.startswith('dna'):
   assert abs(independent_sequence(doc,str(folder/'aioi.gene_tree.nwk'))-doc['scores']['log_sequence'])<1e-7;checks['independent_JC']+=1
 for row in rows:
  if row['variant']!='after':continue
  before=next(r for r in rows if r['variant']=='before' and all(r[k]==row[k] for k in ['cell','method','repeat']))
  a=Path(before['measurement']['folder']);b=Path(row['measurement']['folder'])
  for name in ['aioi.run.json','aioi.diagnostics.json']:assert scientific(f.read(a/name))==scientific(f.read(b/name))
  for name in ['aioi.gene_tree.nwk','aioi.species_quality.used.tsv']:assert (a/name).read_bytes()==(b/name).read_bytes()
  at=[scientific(json.loads(line)) for line in (a/'aioi.search.jsonl').read_text().splitlines()];bt=[scientific(json.loads(line)) for line in (b/'aioi.search.jsonl').read_text().splitlines()];assert at==bt;checks['exact_pair']+=1
 panels[panel]=dict(planned=planned,statuses=dict(collections.Counter(r['status'] for r in rows)))
release=f.read(BASE/'release-checks-v1/summary.json');safe=f.read(BASE/'sanitize-checks-v1/summary.json');five=f.read(BASE/'five-audit.json');probe_dir='probe'+('-'+o.probe_epoch if o.probe_epoch else '');probe=f.read(BASE/probe_dir/'summary.json')
ci_fix=f.read(BASE/'ci-fix-checks/result.json');assert ci_fix['exit_code']==0
assert all(f.sha(ROOT/name)==sha for name,sha in f.read(BASE/'ci-fix-source.json').items())
assert release['passed'] and safe['passed'] and probe['passed'] and five['all_inferences_success']
manifest=f.read(BASE/'final-source.json');assert all(f.sha(ROOT/name)==sha for name,sha in manifest.items());checks['source_files']=len(manifest)
bundle=f.read(DATA/'benchmarks/results/memory-budget-20261027/original-bundle.json')
assert all(f.sha(ROOT/'aioi_codex_spec_v0.3.0'/name)==sha for name,sha in bundle.items());checks['original_bundle_files']=len(bundle)
summary=dict(passed=True,checks=dict(checks),panels=panels,release=release,sanitize=safe,standing=five,probe=probe,ci_reference_fix=ci_fix,probe_directory=probe_dir,installed=f.engine(BASE/'install/bin/aioi'))
f.dump(BASE/'audit.json',summary);print(json.dumps(dict(passed=True,checks=dict(checks)),indent=2))
