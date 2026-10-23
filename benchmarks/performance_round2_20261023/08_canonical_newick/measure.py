#!/usr/bin/env python3
"""Verify and run one registered warmup + seven alternating paired series."""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import os
import statistics
import subprocess
import time

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py.'
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
parser=argparse.ArgumentParser();parser.add_argument('--series',default='initial');parser.add_argument('--verify-only',action='store_true');parser.add_argument('--sanitizers',action='store_true');parser.add_argument('--duration-plan',type=Path);args=parser.parse_args()
build=OUT/('sanitizer-build' if args.sanitizers else 'build')
folder=OUT/(args.series+('-sanitizers' if args.sanitizers else ''));folder.mkdir(parents=True,exist_ok=True)
if (folder/'raw.json').exists():raise SystemExit('Preserve existing timing series; choose a fresh registered series name.')
def dump(name,value):(folder/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def execute(command,timeout=180):
    start=time.perf_counter()
    try:
        p=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
        result=dict(command=command,exit_code=p.returncode,wall_seconds=time.perf_counter()-start,stdout=p.stdout,stderr=p.stderr,
                    status='success' if p.returncode==0 else 'failed')
        if p.returncode==0:result['metrics']=json.loads(p.stdout)
    except subprocess.TimeoutExpired as e:
        result=dict(command=command,exit_code=None,wall_seconds=time.perf_counter()-start,status='timeout',stdout=str(e.stdout),stderr=str(e.stderr))
    return result
verification=[]
for mode in (['candidate'] if args.sanitizers else ['baseline','candidate']):
    result=execute([str(build/mode),'verify']);verification.append(dict(mode=mode,**result));dump('verification.json',verification)
if not all(row['status']=='success' for row in verification):raise SystemExit('Equivalence validation failed.')
if len(verification)==2 and verification[0]['metrics']!=verification[1]['metrics']:
    # Check counts differ because allocation-elimination changes fault-sweep counts.
    for field in ['status','hash','bytes']:
        if verification[0]['metrics'][field]!=verification[1]['metrics'][field]:raise SystemExit('Independent verification summaries differ.')
if args.verify_only or args.sanitizers:raise SystemExit(0)
cells=[]
for shape in ['balanced','comb']:
    for leaves in [10,100,1000,10000]:
        for lengths in [0,1]:
            iterations=min(5000,max(1,(500000 if shape=='balanced' else 50000)//leaves))
            cells.append(dict(mode='canonical',shape=shape,leaves=leaves,lengths=lengths,iterations=iterations,duplicate=0))
for mode in ['nni','root']:
    for leaves,iterations in [(10,20),(50,3),(100,1)]:
        for duplicate in [0,1]:cells.append(dict(mode=mode,shape='balanced',leaves=leaves,lengths=0,iterations=iterations,duplicate=duplicate))
if args.duration_plan:
    plan=json.loads(args.duration_plan.read_text())
    registered={row['key']:row for row in plan['cells']}
    for cell in cells:
        key=f"{cell['mode']}-{cell['shape']}-{cell['leaves']}-l{cell['lengths']}-d{cell['duplicate']}"
        row=registered[key]
        assert cell['iterations']==row['original_iterations']
        cell['iterations']=row['planned_iterations']
    assert len(cells)==len(registered)==28
def command(mode,cell,probe=False):
    return [str(build/mode),cell['mode'],cell['shape'],str(cell['leaves']),str(cell['lengths']),str(1 if probe else cell['iterations']),str(cell['duplicate'])]
rows=[];summaries=[];probes=[]
for index,cell in enumerate(cells):
    key=f"{cell['mode']}-{cell['shape']}-{cell['leaves']}-l{cell['lengths']}-d{cell['duplicate']}"
    pair=[]
    for mode in ['baseline','candidate']:
        probe=dict(cell=cell,key=key,version=mode,**execute(command(mode,cell,True),timeout=60));probes.append(probe);pair.append(probe);dump('probes.json',probes)
    if any(x['status']!='success' for x in pair):
        summaries.append(dict(cell=cell,key=key,status='failed-boundary-probe',probe_statuses={x['version']:x['status'] for x in pair}));dump('summary.json',summaries);continue
    for rep in range(-1,7):
        for mode in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
            result=execute(command(mode,cell));rows.append(dict(cell=cell,key=key,version=mode,rep=rep,warmup=rep==-1,**result));dump('raw.json',rows)
    selected=[x for x in rows if x['key']==key and not x['warmup']]
    ratios=[];equivalent=True;allocation_deltas=[]
    for rep in range(7):
        p={x['version']:x for x in selected if x['rep']==rep}
        if any(x['status']!='success' for x in p.values()):equivalent=False;continue
        a,b=p['baseline']['metrics'],p['candidate']['metrics']
        if any(a[field]!=b[field] for field in ['hash','bytes','visited','iterations']):equivalent=False
        ratios.append(b['kernel_wall_seconds']/a['kernel_wall_seconds'])
        allocation_deltas.append(a['allocations_per_invocation']-b['allocations_per_invocation'])
    summary=dict(cell=cell,key=key,status='success' if equivalent and len(ratios)==7 else 'incomplete-or-different',
      measured_processes=len(selected),status_counts=dict(collections.Counter(x['status'] for x in selected)),identical_outputs_and_work=equivalent,
      paired_ratios=ratios,median_paired_ratio=statistics.median(ratios) if ratios else None,
      allocations_saved_per_invocation=allocation_deltas)
    for mode in ['baseline','candidate']:
        samples=[x for x in selected if x['version']==mode and x['status']=='success']
        summary[mode]={field:statistics.median(x['metrics'][field] for x in samples) if samples else None
                       for field in ['setup_seconds','kernel_wall_seconds','kernel_cpu_seconds','process_cpu_seconds','process_peak_rss_bytes','allocation_probe_allocations','allocation_probe_iterations','allocations_per_invocation']}
        summary[mode]['process_wall_seconds']=statistics.median(x['wall_seconds'] for x in samples) if samples else None
    summaries.append(summary);dump('summary.json',summaries)
    print(key,summary['status'],summary['median_paired_ratio'],flush=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
dump('manifest.json',{'binary_hashes':{name:sha(build/name) for name in ['baseline','candidate']},
  'measurement_script_sha256':sha(Path(__file__).resolve()),
  'duration_plan':str(args.duration_plan) if args.duration_plan else None,'duration_plan_sha256':sha(args.duration_plan) if args.duration_plan else None,
  'registered_cells':len(cells),'completed_cells':sum(x['status']=='success' for x in summaries),'sample_processes':len(rows),
  'probe_processes':len(probes),'clock':'steady_clock kernel, perf_counter process','peak_rss_units':'bytes on macOS',
  'conditions':'shared Apple M2 Max macOS host; study-wide serialized execution; external user and OS activity possible'})
