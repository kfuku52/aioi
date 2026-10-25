#!/usr/bin/env python3
"""Serial alternating fixed-work kernels; do not overlap builds or tests."""
import argparse,hashlib,json,math,os,platform,statistics,subprocess,time
from pathlib import Path
assert os.environ.get("AIOI_ROUND2_LOCK_HELD")=="1", "Use benchmarks/performance_round2_20261023/run_serial.py"
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--kernels',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--integrated',action='store_true');p.add_argument('--include-roots',action='store_true');p.add_argument('--calibration',type=Path);p.add_argument('--minimum-seconds',type=float,default=.25);o=p.parse_args();o.directory.mkdir(parents=True,exist_ok=False)
def spr(n,s,r,limit,loops=1,digest='local'):return ['spr',n,s,r,limit,loops,digest]
small=[spr(64,s,r,1000000,3,'full') for s in ['balanced','ladder'] for r in [0,2,5]]
large=[spr(1000,s,r,4096) for s in ['balanced','ladder'] for r in [2,5]]
prefix=[spr(1000,s,r,1,50) for s in ['balanced','ladder'] for r in [0,2,5]]
plan={99:small+large+prefix} if o.integrated else {1:[small[0],small[3],prefix[0],prefix[3]],2:[small[2],small[5],large[1],large[3]],3:[['nni',1000,s,0,lim,loops,'local'] for lim,loops in [(1,50),(1000000,3)] for s in ['balanced','ladder']],4:[small[0],small[3],large[0],large[2]],6:[small[2],small[5],large[1],large[3]],8:[['root',1000,s,0,lim,loops,'local'] for lim,loops in [(32,10),(1000000,3)] for s in ['balanced','ladder']],9:[small[2],small[5],large[0],large[2]]}
if o.include_roots:
 assert o.integrated,'--include-roots requires --integrated'
 plan[99]+=[['root',1000,shape,0,limit,loops,'local'] for limit,loops in [(32,10),(1000000,3)] for shape in ['balanced','ladder']]
if o.calibration:
 calibration=json.loads(o.calibration.read_text())
 for works in plan.values():
  for position,original in enumerate(works):
   w=list(original);works[position]=w
   samples=[r['before_seconds'] for r in calibration if r['work']==w and r['before_seconds']]
   assert samples,'Missing predeclared workload calibration'
   w[5]*=max(1,math.ceil(o.minimum_seconds/statistics.median(samples)))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,value):(o.directory/name).write_text(json.dumps(value,indent=2)+'\n')
bins={i:(o.kernels/f'kernel{i:02}').resolve() for i in [0,*plan]}
protocol=dict(started=time.strftime('%Y-%m-%dT%H:%M:%S%z'),host=platform.platform(),processor=subprocess.check_output(['/usr/sbin/sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),load_average=os.getloadavg(),compiler=subprocess.check_output(['/usr/bin/c++','--version'],text=True),binaries={i:dict(path=str(b),sha256=sha(b)) for i,b in bins.items()},calibration_sha256=sha(o.calibration) if o.calibration else None,minimum_seconds=o.minimum_seconds,driver_sha256=sha(Path(__file__)),kernel_source_sha256=sha(Path(__file__).with_name('kernel.cpp')),repetitions=7,warmups=1,deadline_seconds=60,plan=plan,order='Serial AB/BA alternating; no builds/tests/audits overlap',scope='Candidate generation plus declared checksum, not inference',gate='Every checksum/count identical; reproducible time benefit; inspect prefix/RSS tradeoffs')
dump('protocol.json',protocol);rows=[];summaries=[]
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
def run(i,w,rep):
 argv=[str(bins[i]),*map(str,w)];began=time.perf_counter()
 try:
  proc=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=60)
  row=dict(variant=i,work=w,repetition=rep,argv=argv,process_wall=time.perf_counter()-began,load_average=os.getloadavg(),exit_code=proc.returncode,status='success' if proc.returncode==0 else 'failed',stderr=proc.stderr)
  if proc.returncode==0:
   try:row.update(json.loads(proc.stdout))
   except (ValueError,TypeError) as error:row.update(status='output-error',error=str(error),stdout=proc.stdout)
 except subprocess.TimeoutExpired:row=dict(variant=i,work=w,repetition=rep,argv=argv,status='timeout',process_wall=time.perf_counter()-began)
 if row['status']=='success' and not all(k in row for k in ['seconds','peak_rss_bytes','visited','checksum']):row.update(status='output-error',error='Missing kernel fields')
 rows.append(row);dump('attempts.json',rows);return row
all_valid=True
for i,works in plan.items():
 for w in works:
  warmup={side:run(side,w,-1) for side in [0,i]}
  def equal(pair):return all(r['status']=='success' for r in pair.values()) and (pair[0]['visited'],pair[0]['checksum'])==(pair[i]['visited'],pair[i]['checksum'])
  warmup_ok=equal(warmup);ratios=[];pairs=[];valid=warmup_ok
  for rep in range(7):
   if warmup_ok:
    pair={side:run(side,w,rep) for side in ([0,i] if rep%2==0 else [i,0])}
   else:
    pair={side:dict(variant=side,work=w,repetition=rep,status='not-run-preflight-failed') for side in [0,i]};rows.extend(pair.values());dump('attempts.json',rows)
   pairs.append(pair);valid=equal(pair) and valid
   if equal(pair):ratios.append(pair[i]['seconds']/pair[0]['seconds'])
  s=dict(variant=i,work=w,median_ratio=statistics.median(ratios) if ratios else None,wins=sum(r<1 for r in ratios),pairs=len(ratios),planned_pairs=7,warmup_valid=warmup_ok,checksums_match=valid,ratios=ratios)
  for side,label in [(0,'before'),(i,'after')]:
   completed=[pair[side] for pair in pairs if pair[side]['status']=='success']
   s[label+'_seconds']=statistics.median(r['seconds'] for r in completed) if completed else None
   s[label+'_peak_rss']=statistics.median(r['peak_rss_bytes'] for r in completed) if completed else None
  summaries.append(s);dump('summary.json',summaries);print(json.dumps(s),flush=True);all_valid=valid and all_valid
for i,b in bins.items():assert sha(b)==protocol['binaries'][i]['sha256']
assert all_valid,'Failed/mismatching/planned-not-run rows retained; inspect attempts.json'
