"""Fresh paired timing of the integrated implementation before/after block reuse."""
import argparse,collections,json,os,sys,time,statistics,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT);p.add_argument('--directory',type=Path,required=True);p.add_argument('--panel',choices=['dna-default','dna-auto','aa','prefix','large'],required=True);o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
DATA=o.data_root.resolve();BASE=o.directory.resolve();OUT=BASE/('timing-'+o.panel);OUT.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(DATA/'benchmarks/generax'));import fair_compare as f
study=f.read(Path(__file__).with_name('suite.json'))
if o.panel.startswith('dna'):
 cells=study['known_DNA']['cells'];methods=['DTL','DTLX'];warmups=1;repeats=3;limit='2GiB' if o.panel=='dna-auto' else None
else:
 cells=[study['cells'][{'aa':0,'prefix':1,'large':2}[o.panel]]];methods=['none'] if o.panel=='large' else ['DTL','DTLX'];warmups=int(o.panel=='aa');repeats=2 if o.panel=='large' else 3;limit={'aa':'48MiB','prefix':'128MiB','large':'2GiB'}[o.panel]
engines={k:f.engine(path) for k,path in {'before':BASE/'baseline-build/aioi','after':BASE/'install/bin/aioi'}.items()}
rows=[]
for i,cell in enumerate(cells):
 for method in methods:
  for repeat in range(warmups+repeats):
   for variant in (['before','after'] if (i+repeat)%2==0 else ['after','before']):
    rows.append(dict(cell=cell['id'],method=method,repeat=repeat,warmup=repeat<warmups,variant=variant,status='not-run'))
protocol=dict(panel=o.panel,engines=engines,cells=cells,planned=len(rows),warmups=warmups,repeats=repeats,memory_limit=limit,host=f.host(),script_sha256=f.sha(Path(__file__)),limits='Same model, initial tree, seed, CPU and evaluation/round ceilings. Prefix rows are partial, not completion times. Synthetic AA data is a memory/performance control.')
f.dump(OUT/'protocol.json',protocol);f.dump(OUT/'attempts.json',rows)
def normalize(value):
 if isinstance(value,dict):return {k:normalize(v) for k,v in value.items() if k!='software_version'}
 if isinstance(value,list):return list(map(normalize,value))
 return value
def signature(folder):
 result={};metadata={}
 for path in sorted(folder.glob('aioi.*')):
  if path.suffix=='.json':
   doc=f.read(path)
   for key in ['arguments','git_commit','memory']:
    if key in doc:metadata[path.name+'.'+key]=doc.pop(key)
   for key in ['seconds','peak_rss_bytes','backend']:
    if key in doc.get('runtime',{}):metadata[path.name+'.runtime.'+key]=doc['runtime'].pop(key)
   for key in ['current_parameter_generation_solves','current_parameter_generation_cache','root_directional_cache']:
    if key in doc.get('solver',{}):metadata[path.name+'.solver.'+key]=doc['solver'].pop(key)
   for key in list(doc.get('parameter_diagnostics') or {}):
    if (key.startswith('DTL_') and 'cache' in key) or key in ['DTL_backend_builds','DTL_backend_reuses','DTL_rate_score_reuses','DTL_rate_backend_hits','DTL_rate_score_entry_limit']:
     metadata[path.name+'.parameters.'+key]=doc['parameter_diagnostics'].pop(key)
   result[path.name]=f.digest(normalize(doc))
  elif path.suffix=='.jsonl':result[path.name]=f.digest([normalize(json.loads(line)) for line in path.read_text().splitlines()])
  else:result[path.name]=f.sha(path)
 assert {'aioi.run.json','aioi.diagnostics.json','aioi.gene_tree.nwk','aioi.search.jsonl','aioi.species_quality.used.tsv'}.issubset(result)
 return result,metadata
for number,row in enumerate(rows):
 cell=next(c for c in cells if c['id']==row['cell']);paths={k:str(Path(v) if Path(v).is_absolute() else DATA/v) for k,v in cell['paths'].items()}
 assert {k:f.sha(v) for k,v in paths.items()}==cell['sha256']
 folder=OUT/'runs'/f'{number:04d}-{row["variant"]}-{row["method"]}'
 args=[engines[row['variant']]['path'],'evaluate' if o.panel=='large' else 'infer','--species-tree',paths['species'],'--gene-tree',paths['initial'],'--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype','dna' if o.panel.startswith('dna') else 'aa','--model','JC' if o.panel.startswith('dna') else 'LG+G4+I','--reconciliation',row['method'],'--root-support','off','--prefix',str(folder/'aioi')]
 if limit:args+=['--memory-limit',limit]
 args+=['--parameter-mode','fixed' if o.panel in ['prefix','large'] else 'ml','--root-search','fixed' if o.panel in ['prefix','large'] else 'all']
 if o.panel!='large':
  args+=['--topology-moves','spr','--spr-radius','5','--candidate-refinements','24','--max-rounds','1' if o.panel=='prefix' else '100','--max-evaluations','40' if o.panel=='prefix' else '500000' if o.panel=='aa' else '1000000000','--threads','1','--seed','0']
  if row['method']=='DTLX':args+=['--x-rate','fixed:0.3' if o.panel=='prefix' else 'auto']
  if o.panel=='prefix':
   rates=OUT/'rates.json';f.dump(rates,dict(duplication=.1,transfer=.04,loss=.2));args+=['--dtl-parameters',str(rates)]
 row.update(command=args,status='running');f.dump(OUT/'attempts.json',rows)
 try:
  row['measurement']=f.execute(args,folder,time.perf_counter()+(180 if o.panel=='large' else 120));row['status']=row['measurement']['status']
  if row['status'] in ['success','partial']:
   row['signature'],row['metadata']=signature(folder);run=f.read(folder/'aioi.run.json');row['scores']=run['scores'];row['search']=run['search'];row['memory']=run.get('memory')
   if limit:assert row['measurement']['process_peak_rss_bytes']<=row['memory']['limit_bytes']
  row['inventory']=f.inventory(folder)
 except Exception as error:row.update(status='failed',error=repr(error));row['inventory']=f.inventory(folder)
 f.dump(OUT/'attempts.json',rows);print(o.panel,number+1,'/',len(rows),row['method'],row['variant'],row['status'],flush=True)
pairs=[]
for a in rows:
 if a['variant']!='after':continue
 b=next(r for r in rows if all(r[k]==a[k] for k in ['cell','method','repeat']) and r['variant']=='before')
 equal='signature' in b and b['signature']==a.get('signature');q=dict(cell=a['cell'],method=a['method'],repeat=a['repeat'],warmup=a['warmup'],exact=equal,statuses=[b['status'],a['status']])
 if equal:q.update(wall_ratio=a['measurement']['wall_seconds']/b['measurement']['wall_seconds'],rss_ratio=a['measurement']['process_peak_rss_bytes']/b['measurement']['process_peak_rss_bytes'],completion_time_ratio=a['status']==b['status']=='success')
 pairs.append(q)
f.dump(OUT/'pairs.json',pairs);f.dump(OUT/'summary.json',dict(planned=len(rows),statuses=dict(collections.Counter(r['status'] for r in rows)),pairs=len(pairs),exact=sum(q['exact'] for q in pairs)))
assert all(q['exact'] for q in pairs),'Scientific output mismatch; all rows retained'
assert not any(r['status'] in ['failed','not-run','running'] for r in rows)
assert all(f.engine(Path(engine['path']))==engine for engine in engines.values())
