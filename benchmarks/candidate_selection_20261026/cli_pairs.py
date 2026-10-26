#!/usr/bin/env python3
"""Exact real CLI pairs on inherited metadata-selected inputs."""
import argparse,collections,json,os,sys,time,statistics
from pathlib import Path
assert os.environ.get("AIOI_ROUND2_LOCK_HELD")=="1", "Use run_serial.py"
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'));import fair_compare as f
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();o.directory.mkdir(parents=True,exist_ok=False)
cfg=f.read(ROOT/'benchmarks/generax/fair_suite.json');cfg['timing_epoch']='candidate-selection-publication-cli-20261026-v1'
data=f.datasets(cfg)
# Input-only selection, before measurements: largest gene count, then lexical ID
# among 100-site inputs; one fixed input receives every native method.
data=sorted((d for d in data if d['sites']==100),key=lambda d:(-d['genes'],d['id']))[0]
engines={'baseline':f.engine(o.baseline),'candidate':f.engine(o.aioi)}
f.dump(o.directory/'protocol.json',dict(config=cfg,dataset=data,engines=engines,host=f.host(),repetitions=7,warmups=1,selection='Maximum genes among 100-site standing inputs, then lexical ID; all native methods',scope='Inherited standing inputs; fixed identical work/evaluation budget; no new accuracy cohort',driver_sha256=f.sha(__file__),collector_sha256=f.sha(ROOT/'benchmarks/generax/fair_compare.py')))
def normalize(value):
 if isinstance(value,dict):return {k:normalize(v) for k,v in value.items() if k!='software_version'}
 if isinstance(value,list):return [normalize(v) for v in value]
 return value
def scientific(path):
 value=f.read(path)
 for key in ['arguments','local_msc_profile_seconds','git_commit']:value.pop(key,None)
 for key in ['seconds','peak_rss_bytes']:value.get('runtime',{}).pop(key,None)
 return normalize(value)
rows=[];summaries=[]
for method in ['aioi_DL','aioi_DTL','aioi_DTLX']:
 ratios=[];differences=[]
 for rep in range(-1,7):
  pair={}
  for variant in (['baseline','candidate'] if rep%2==0 or rep<0 else ['candidate','baseline']):
   folder=o.directory/'runs'/f'{method}-{rep}-{variant}'
   row=dict(method=method,variant=variant,repetition=rep,**f.execute(f.command(data,method,Path(engines[variant]['path']),cfg,folder),folder,time.perf_counter()+60))
   if row['status'] in ['success','partial'] and not row['finished_before_deadline']:row['status']='late-output'
   rows.append(row);pair[variant]=row;f.dump(o.directory/'attempts.json',rows)
  if all(r['status']=='success' and r['finished_before_deadline'] for r in pair.values()):
   a,b=[Path(pair[v]['folder']) for v in ['baseline','candidate']]
   same=scientific(a/'aioi.run.json')==scientific(b/'aioi.run.json')
   tree=(a/'aioi.gene_tree.nwk').read_bytes()==(b/'aioi.gene_tree.nwk').read_bytes()
   traces=[ [normalize(json.loads(line)) for line in (folder/'aioi.search.jsonl').read_text().splitlines()] for folder in [a,b]]
   if not (same and tree and traces[0]==traces[1]):differences.append(dict(repetition=rep,record=same,tree=tree,trace=traces[0]==traces[1]))
   if rep>=0:ratios.append(pair['candidate']['wall_seconds']/pair['baseline']['wall_seconds'])
  else:differences.append(dict(repetition=rep,statuses={k:dict(status=v['status'],finished_before_deadline=v['finished_before_deadline']) for k,v in pair.items()}))
 summary=dict(method=method,dataset=data['id'],pairs=len(ratios),ratios=ratios,median_ratio=statistics.median(ratios) if ratios else None,differences=differences,statuses=dict(collections.Counter(r['status'] for r in rows if r['method']==method)))
 summaries.append(summary);f.dump(o.directory/'summary.json',summaries);print(json.dumps(summary),flush=True)
for k,e in engines.items():assert f.engine(Path(e['path']))==e
assert not any(r['differences'] for r in summaries),'Inspect retained scientific differences/failures'
