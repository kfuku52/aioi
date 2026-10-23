from pathlib import Path
import os,subprocess,json,time,hashlib,statistics
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];out=r/'benchmarks/results/performance-round2-20261023/03_native_clear';build=out/'build';registration=json.loads((r/'docs/performance_round2_20261023/03_native_clear/registration.json').read_text())
series=os.environ.get('NATIVE_CLEAR_SERIES','first');folder=out/('measure-'+series);folder.mkdir(exist_ok=False)
raw=[];pairs=[]
for cell in registration['cells']:
 for rep in range(-1,7):
  group=[]
  for variant in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
   binary=build/(variant+'-driver');command=[str(binary),cell['datatype'],str(cell['taxa']),str(cell['sites']),str(cell['preparations']),str(int(cell['incremental'])),cell['name']];started=time.perf_counter();p=subprocess.run(command,text=True,capture_output=True);wall=time.perf_counter()-started
   prefix=folder/(cell['name']+'-'+str(rep)+'-'+variant);prefix.with_suffix('.stdout').write_text(p.stdout);prefix.with_suffix('.stderr').write_text(p.stderr)
   row=dict(cell=cell['name'],repetition=rep,warmup=rep<0,variant=variant,command=command,command_sha256=hashlib.sha256(json.dumps(command).encode()).hexdigest(),binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),exit_code=p.returncode,process_wall_seconds=wall)
   try:row['metrics']=json.loads(p.stdout)
   except Exception:row['metrics']=None
   raw.append(row);group.append(row);(folder/'raw.json').write_text(json.dumps(raw,indent=2)+'\n')
  a=next(x for x in group if x['variant']=='baseline');b=next(x for x in group if x['variant']=='candidate');valid=all(x['exit_code']==0 and x['metrics'] for x in group)
  exact=valid and all(a['metrics'][k]==b['metrics'][k] for k in ['digest','native_rows','native_calls'])
  pair=dict(cell=cell['name'],repetition=rep,warmup=rep<0,valid=bool(valid),exact=bool(exact))
  if valid:
   for key in ['native_prepare_seconds','public_edge_seconds','cpu_seconds','peak_rss_bytes']:pair[key+'_ratio']=b['metrics'][key]/a['metrics'][key]
   pair['process_wall_seconds_ratio']=b['process_wall_seconds']/a['process_wall_seconds']
  pairs.append(pair);(folder/'pairs.json').write_text(json.dumps(pairs,indent=2)+'\n');print(cell['name'],rep,'exact',exact,'native ratio',pair.get('native_prepare_seconds_ratio'),flush=True)
summary=[]
for cell in registration['cells']:
 selected=[p for p in pairs if p['cell']==cell['name'] and not p['warmup']];valid=[p for p in selected if p['valid']]
 record=dict(cell=cell['name'],planned_pairs=7,valid_pairs=len(valid),exact_pairs=sum(p['exact'] for p in selected))
 if valid:
  for key in ['native_prepare_seconds','public_edge_seconds','cpu_seconds','peak_rss_bytes','process_wall_seconds']:record['median_paired_'+key+'_ratio']=statistics.median(p[key+'_ratio'] for p in valid)
  record['native_faster_pairs']=sum(p['native_prepare_seconds_ratio']<1 for p in valid)
 summary.append(record)
(folder/'summary.json').write_text(json.dumps(dict(cells=summary,processes=len(raw),failures=sum(x['exit_code']!=0 for x in raw),planned_processes=64),indent=2)+'\n');print(json.dumps(summary,indent=2))
