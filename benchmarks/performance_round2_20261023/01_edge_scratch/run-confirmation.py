#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,statistics,subprocess,time,sys,resource
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent;out=r/'benchmarks/results/performance-round2-20261023/01_edge_scratch';protocol=json.loads((here/'protocol.json').read_text())
series=sys.argv[1] if len(sys.argv)>1 else 'initial';multipliers=json.loads((here/'confirmation-protocol.json').read_text())['multipliers'] if series=='confirmation' else {};assert not (out/(series+'-raw.json')).exists(),'preserve prior raw series; choose a new series name';raw=[];cells=[]
for cell in protocol['timing_cells']:
 model,sites,length=cell.split(':')
 for operation in protocol['operations']:
  runs=[]
  for rep in range(7):
   for mode in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
    command=[str(out/('driver-baseline' if mode=='baseline' else 'driver')),mode,model,sites,length,operation,str(multipliers.get(cell+'/'+operation,1))];start=time.perf_counter();cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
     p=subprocess.run(command,capture_output=True,text=True,timeout=120);row=dict(cell=cell,operation=operation,rep=rep,mode=mode,command=command,process_wall_seconds=time.perf_counter()-start,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,status='success' if p.returncode==0 else 'failed')
     if p.returncode==0:row.update(json.loads(p.stdout))
    except subprocess.TimeoutExpired as e:row=dict(cell=cell,operation=operation,rep=rep,mode=mode,command=command,process_wall_seconds=time.perf_counter()-start,status='timeout',stdout=str(e.stdout),stderr=str(e.stderr),exit_code=None)
    after=resource.getrusage(resource.RUSAGE_CHILDREN);row['process_cpu_seconds']=after.ru_utime+after.ru_stime-cpu.ru_utime-cpu.ru_stime;row['load_average']=os.getloadavg();raw.append(row);runs.append(row);(out/(series+'-raw.json')).write_text(json.dumps(raw,indent=2)+'\n')
  ratios=[];equivalent=True
  for rep in range(7):
   pair={x['mode']:x for x in runs if x['rep']==rep}
   if all(x['status']=='success' for x in pair.values()):
    a,b=pair['baseline'],pair['candidate'];ratios.append(b['seconds']/a['seconds']);equivalent&=a['checksum']==b['checksum'] and a['iterations']==b['iterations']
  summary=dict(cell=cell,operation=operation,success=sum(x['status']=='success' for x in runs),denominator=14,paired_ratios=ratios,median_paired_ratio=statistics.median(ratios) if ratios else None,bit_identical=equivalent)
  for mode in ['baseline','candidate']:
   a=[x for x in runs if x['mode']==mode and x['status']=='success'];summary[mode]={k:statistics.median(x[k] for x in a) if a else None for k in ['seconds','process_wall_seconds','process_cpu_seconds','peak_rss_bytes','allocations_per_call']}
  cells.append(summary);(out/(series+'-results.json')).write_text(json.dumps(cells,indent=2)+'\n');print(json.dumps(summary),flush=True)
summary=dict(series=series,processes=len(raw),success=sum(x['status']=='success' for x in raw),failed=sum(x['status']=='failed' for x in raw),timeout=sum(x['status']=='timeout' for x in raw),partial=0,missing=0,cells=len(cells),bit_identical=all(x['bit_identical'] for x in cells),max_regression_ratio=max(x['median_paired_ratio'] for x in cells if x['median_paired_ratio'] is not None))
(out/(series+'-summary.json')).write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
