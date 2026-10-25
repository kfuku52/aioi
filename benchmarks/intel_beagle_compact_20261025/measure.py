#!/usr/bin/env python3
"""Registered serial fixed-work pairs on an allocated Intel Linux CPU."""
import argparse, collections, hashlib, json, math, os, platform, re, signal, statistics, subprocess, time
from datetime import datetime, timezone
from pathlib import Path

def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def libraries(path,env):
    paths=set();listing=subprocess.check_output(['ldd',str(path)],text=True,env=env)
    if 'not found' in listing:raise RuntimeError('Unresolved runtime library: '+listing)
    for line in listing.splitlines():
        match=re.search(r'(?:=>\s*)?(/[\S]+)',line)
        if match:paths.add(Path(match[1]).resolve())
    for library in list(paths):
        if library.name.startswith('libhmsbeagle'):
            paths.update(p.resolve() for p in library.parent.glob('libhmsbeagle-cpu*') if p.is_file())
    return {str(p):sha(p) for p in sorted(paths)}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--candidate',type=Path,required=True);parser.add_argument('--protocol',type=Path,required=True);parser.add_argument('--directory',type=Path,required=True)
    options=parser.parse_args();cpu=Path('/proc/cpuinfo').read_text() if platform.system()=='Linux' else ''
    if 'GenuineIntel' not in cpu:raise SystemExit('This timing protocol requires an allocated Intel Linux CPU')
    options.directory.mkdir(parents=True,exist_ok=False);protocol=json.loads(options.protocol.read_text());cases=protocol['fixed_work_cases'];affinity=sorted(os.sched_getaffinity(0));chosen=affinity[0]
    binaries={'baseline':options.baseline.resolve(),'candidate':options.candidate.resolve()}
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    for key in ('LD_LIBRARY_PATH','LD_PRELOAD'):env.pop(key,None)
    inventories={name:{'path':str(path),'sha256':sha(path),'libraries':libraries(path,env)} for name,path in binaries.items()}
    dump(options.directory/'environment.json',{'started_at_utc':datetime.now(timezone.utc).isoformat(),'host':platform.node(),'cpuinfo':cpu.split('\n\n')[0],'allocated_affinity':affinity,'timed_affinity':[chosen],'binaries':inventories,'driver_sha256':sha(Path(__file__)),'protocol_sha256':sha(options.protocol),'new_epoch':True})
    rows=[]
    for repetition in range(-1,protocol['timing']['alternating_measured_pairs']):
        for case_index,case in enumerate(cases):
            for variant in (['baseline','candidate'] if repetition%2==0 else ['candidate','baseline']):
                rows.append({'case':case_index,'configuration':case,'repetition':repetition,'variant':variant,'status':'not-run'})
    ledger=options.directory/'attempts.json';dump(ledger,rows)
    for index,row in enumerate(rows):
        case=row['configuration'];folder=options.directory/f'attempt-{index:04}';folder.mkdir()
        command=['/usr/bin/time','-v',str(binaries[row['variant']]),str(case['taxa']),str(case['sites']),case['datatype'],case['shape'],case['mode']];dump(folder/'command.json',command)
        row['started_at_utc']=datetime.now(timezone.utc).isoformat()
        started=time.perf_counter();process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True,preexec_fn=lambda:os.sched_setaffinity(0,{chosen}))
        try:out,err=process.communicate(timeout=protocol['timing']['max_per_process_seconds']);status='success' if process.returncode==0 else 'failed'
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);out,err=process.communicate();status='timeout'
        row.update(status=status,exit_code=process.returncode,wall_seconds=time.perf_counter()-started)
        (folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
        for key,pattern,factor in [('peak_rss_bytes',r'Maximum resident set size \(kbytes\):\s*(\d+)',1024),('user_seconds',r'User time \(seconds\):\s*([\d.]+)',1),('system_seconds',r'System time \(seconds\):\s*([\d.]+)',1)]:
            match=re.search(pattern,err);row[key]=float(match[1])*factor if match else None
        if status=='success':
            try:row['result']=json.loads(out)
            except json.JSONDecodeError:row['status']='failed';row['parse_error']=True
        dump(ledger,rows)
        # Every frozen warmup pair must agree before any measured work begins.
        if row['repetition']==-1 and index%2==1:
            pair=rows[index-1:index+1]
            if any(r['status']!='success' for r in pair) or any(pair[0]['result'][key]!=pair[1]['result'][key] for key in ('work','checksum','patterns','backend','initial_likelihood')):
                dump(options.directory/'preflight-failure.json',pair);return 1
        if index%24==23:print(f'{index+1}/{len(rows)} fixed-work attempts recorded',flush=True)
    summaries=[];differences=[]
    for case_index,case in enumerate(cases):
        ratios=[];wall=[];rss=[]
        for repetition in range(protocol['timing']['alternating_measured_pairs']):
            pair={r['variant']:r for r in rows if r['case']==case_index and r['repetition']==repetition}
            if any(r['status']!='success' for r in pair.values()):continue
            before,after=pair['baseline'],pair['candidate']
            for key in ('work','checksum','patterns','backend','initial_likelihood'):
                if before['result'][key]!=after['result'][key]:differences.append({'case':case_index,'repetition':repetition,'key':key})
            ratios.append(after['result']['inner_seconds']/before['result']['inner_seconds']);wall.append(after['wall_seconds']/before['wall_seconds'])
            if before['peak_rss_bytes'] and after['peak_rss_bytes']:rss.append(after['peak_rss_bytes']/before['peak_rss_bytes'])
        summaries.append({'configuration':case,'pairs':len(ratios),'inner_ratios':ratios,'median_inner_ratio':statistics.median(ratios) if ratios else None,'median_process_wall_ratio':statistics.median(wall) if wall else None,'median_rss_ratio':statistics.median(rss) if rss else None})
    medians=[s['median_inner_ratio'] for s in summaries if s['median_inner_ratio'] is not None]
    summary={'finished_at_utc':datetime.now(timezone.utc).isoformat(),'planned':len(rows),'statuses':dict(collections.Counter(r['status'] for r in rows)),'scientific_differences':differences,'cells':summaries,'geometric_inner_ratio':math.exp(statistics.mean(math.log(x) for x in medians)) if medians else None,'worst_cell_ratio':max(medians) if medians else None}
    for name,path in binaries.items():
        if inventories[name]!={'path':str(path),'sha256':sha(path),'libraries':libraries(path,env)}:raise RuntimeError('Measured engine inventory changed')
    dump(options.directory/'summary.json',summary);print(json.dumps({k:v for k,v in summary.items() if k!='cells'}),flush=True)
    return int(bool(differences) or any(r['status']!='success' for r in rows))

if __name__=='__main__':raise SystemExit(main())
