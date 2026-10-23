#!/usr/bin/env python3
"""Run under the study's single serialization lock; every failed sample is kept."""
import argparse, datetime, hashlib, json, os, statistics, subprocess, time
from pathlib import Path
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','use run_serial.py'
parser=argparse.ArgumentParser();parser.add_argument('--series',default='first');parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
ROOT=Path(__file__).resolve().parents[3];OWN=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/02_derivative_products';BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-build';SNAP=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
if not (BASE/'libaioi_core.a').exists():
 with (OUT/'not-ready.jsonl').open('a') as f:f.write(json.dumps(dict(status='baseline-not-ready',at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),archive=str(BASE/'libaioi_core.a')))+'\n')
 raise SystemExit('baseline is not ready; lock released without waiting')
DRIVERS={mode:OUT/('build/'+mode+'-driver') for mode in ['baseline','candidate']}
verification={}
for mode,driver in DRIVERS.items():
 cmd=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64','-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-Wall','-Wextra','-Wpedantic','-Wconversion','-Wshadow','-I'+str(SNAP/'include'),'-I'+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412'),str(OUT/'source/baseline.cpp'),str(OUT/'source/candidate.cpp'),str(OWN/'driver.cpp')]
 if mode=='candidate':cmd.append(str(OUT/'source/likelihood.cpp'))
 cmd += [str(BASE/'libaioi_core.a'),'-L'+str(BASE/'lib'),'-lhmsbeagle','-Wl,-rpath,'+str(BASE/'lib'),'-Wl,-search_paths_first','-Wl,-headerpad_max_install_names','-o',str(driver)]
 (OUT/(mode+'-build-command.json')).write_text(json.dumps(cmd,indent=2)+'\n');p=subprocess.run(cmd,capture_output=True,text=True);(OUT/(mode+'-build.log')).write_text(p.stdout+p.stderr);p.check_returncode()
 cmd=[str(driver),'verify',str(OUT/(mode+'-actual-bits.jsonl'))];p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(OUT/(mode+'-verification.log')).write_text(p.stdout+p.stderr);(OUT/(mode+'-verification-command.json')).write_text(json.dumps(cmd)+'\n');p.check_returncode();verification[mode]=json.loads(p.stdout)
(OUT/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
left=(OUT/'baseline-actual-bits.jsonl').read_text().splitlines();right=(OUT/'candidate-actual-bits.jsonl').read_text().splitlines()
equivalence=dict(status='passed' if left==right else 'failed',baseline_records=len(left),candidate_records=len(right),first_difference=next((dict(record=i+1,baseline=a,candidate=b) for i,(a,b) in enumerate(zip(left,right)) if a!=b),None))
(OUT/'actual-equivalence.json').write_text(json.dumps(equivalence,indent=2)+'\n')
if left!=right:raise SystemExit('actual baseline/candidate returned-bit or exception transcript differs; no timing')

hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [OWN/'prepare.py',OWN/'production.patch',OWN/'driver.cpp',OWN/'run.py',OUT/'source/baseline.cpp',OUT/'source/candidate.cpp',OUT/'source/likelihood.cpp',*DRIVERS.values(),OUT/'baseline-actual-bits.jsonl',OUT/'candidate-actual-bits.jsonl',BASE/'libaioi_core.a',BASE/'CMakeFiles/aioi_core.dir/flags.make',BASE/'CMakeFiles/aioi.dir/link.txt',SNAP/'src/sequence/likelihood.cpp']};(OUT/'hashes.json').write_text(json.dumps(hashes,indent=2)+'\n');(OUT/(args.series+'-hashes.json')).write_text(json.dumps(hashes,indent=2)+'\n')
print(json.dumps(verification),flush=True)
if args.verify_only:raise SystemExit(0)
raw=[];cells=[]
for cell in ['dna_tiny','dna_many','aa_many','dna_uncached','dna_zero','aa_zero']:
 rows=[]
 for rep in range(-1,7):
  for mode in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
   cmd=[str(DRIVERS[mode]),mode,cell];start=time.perf_counter();row=dict(cell=cell,rep=rep,warmup=rep==-1,mode=mode,command=cmd,started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
   try:
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);row.update(process_wall_seconds=time.perf_counter()-start,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,status='success' if p.returncode==0 else 'failed')
    if p.returncode==0:row.update(json.loads(p.stdout))
   except subprocess.TimeoutExpired as exc:row.update(process_wall_seconds=time.perf_counter()-start,exit_code=None,status='timeout',stdout=str(exc.stdout or ''),stderr=str(exc.stderr or ''))
   rows.append(row);raw.append(row);(OUT/(args.series+'-raw.json')).write_text(json.dumps(raw,indent=2)+'\n')
 ratios=[];equivalent=True
 for rep in range(7):
  pair={r['mode']:r for r in rows if r['rep']==rep}
  if all(r['status']=='success' for r in pair.values()):
   if pair['candidate']['hash']!=pair['baseline']['hash']:equivalent=False
   ratios.append(pair['candidate']['kernel_seconds']/pair['baseline']['kernel_seconds'])
 row=dict(cell=cell,measured_pairs=7,successful_pairs=len(ratios),equivalent=equivalent,median_paired_kernel_ratio=statistics.median(ratios) if ratios else None,paired_kernel_ratios=ratios)
 for mode in ['baseline','candidate']:
  samples=[r for r in rows if r['rep']>=0 and r['mode']==mode and r['status']=='success'];row[mode]={key:statistics.median(r[key] for r in samples) if samples else None for key in ['kernel_seconds','setup_seconds','process_wall_seconds','cpu_seconds','peak_rss_bytes']}
 cells.append(row);(OUT/(args.series+'-results.json')).write_text(json.dumps(cells,indent=2)+'\n');print(json.dumps(row),flush=True)
(OUT/(args.series+'-summary.json')).write_text(json.dumps(dict(series=args.series,measured_cells=6,measured_pairs=42,processes=96,failures=sum(r['status']!='success' for r in raw),verification=verification,cells=cells),indent=2)+'\n')
