#!/usr/bin/env python3
"""Same-CPU, same-work CLI controls; keep every planned or censored attempt."""
import argparse,collections,json,os,platform,re,signal,statistics,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
from measure import dump,sha,libraries

def scientific(value):
    value=json.loads(json.dumps(value))
    for key in ('arguments','git_commit','local_msc_profile_seconds'):value.pop(key,None)
    for key in ('seconds','peak_rss_bytes'):value.get('runtime',{}).pop(key,None)
    return value

def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
    cpu=Path('/proc/cpuinfo').read_text() if platform.system()=='Linux' else ''
    if 'GenuineIntel' not in cpu:raise SystemExit('An allocated Intel Linux CPU is required')
    plan=json.loads(o.protocol.read_text());o.directory.mkdir(parents=True,exist_ok=False);affinity=sorted(os.sched_getaffinity(0));chosen=affinity[0]
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    for key in ('LD_LIBRARY_PATH','LD_PRELOAD'):env.pop(key,None)
    engines={name:path.resolve() for name,path in [('baseline',o.baseline),('candidate',o.candidate)]}
    inventories={name:{'path':str(path),'sha256':sha(path),'libraries':libraries(path,env)} for name,path in engines.items()}
    dump(o.directory/'environment.json',{'started_at_utc':datetime.now(timezone.utc).isoformat(),'host':platform.node(),'cpuinfo':cpu.split('\n\n')[0],'affinity':[chosen],'engines':inventories,'protocol_sha256':sha(o.protocol),'driver_sha256':sha(Path(__file__))})
    rows=[{'case':i,'dataset':case['dataset'],'method':case['method'],'repetition':rep,'variant':variant,'status':'not-run'} for rep in range(-1,plan['measured_pairs']) for i,case in enumerate(plan['cases']) for variant in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline'])]
    dump(o.directory/'attempts.json',rows)
    for index,row in enumerate(rows):
        folder=(o.directory/f'attempt-{index:03}').resolve();folder.mkdir();case=plan['cases'][row['case']]
        args=[str(engines[row['variant']]) if arg=='/BINARY' else arg.replace('/OUTPUT',str(folder)) for arg in case['command']]
        dump(folder/'command.json',args);row['started_at_utc']=datetime.now(timezone.utc).isoformat();started=time.perf_counter();proc=subprocess.Popen(['/usr/bin/time','-v',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True,preexec_fn=lambda:os.sched_setaffinity(0,{chosen}))
        try:out,err=proc.communicate(timeout=plan['whole_command_wall_seconds']);status={0:'success',6:'partial'}.get(proc.returncode,'failed')
        except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);out,err=proc.communicate();status='timeout'
        row.update(status=status,exit_code=proc.returncode,wall_seconds=time.perf_counter()-started,folder=str(folder))
        (folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
        for key,pattern,factor in [('peak_rss_bytes',r'Maximum resident set size \(kbytes\):\s*(\d+)',1024),('user_seconds',r'User time \(seconds\):\s*([\d.]+)',1),('system_seconds',r'System time \(seconds\):\s*([\d.]+)',1)]:
            match=re.search(pattern,err);row[key]=float(match[1])*factor if match else None
        dump(o.directory/'attempts.json',rows);print(json.dumps({k:row[k] for k in ('dataset','method','repetition','variant','status','wall_seconds')}),flush=True)
    summaries=[];differences=[]
    for case_index,case in enumerate(plan['cases']):
        wall=[];memory=[];completed=0
        for rep in range(-1,plan['measured_pairs']):
            pair={r['variant']:r for r in rows if r['case']==case_index and r['repetition']==rep}
            if any(r['status']!='success' for r in pair.values()):continue
            before,after=pair['baseline'],pair['candidate'];folders=[Path(r['folder']) for r in (before,after)]
            records=[json.loads((f/'aioi.run.json').read_text()) for f in folders]
            checks={'scientific':scientific(records[0])==scientific(records[1]),'tree':(folders[0]/'aioi.gene_tree.nwk').read_bytes()==(folders[1]/'aioi.gene_tree.nwk').read_bytes(),'trace':(folders[0]/'aioi.search.jsonl').read_bytes()==(folders[1]/'aioi.search.jsonl').read_bytes()}
            if not all(checks.values()):differences.append({'case':case_index,'repetition':rep,**checks})
            if rep>=0:
                completed+=1;wall.append(after['wall_seconds']/before['wall_seconds'])
                if before['peak_rss_bytes'] and after['peak_rss_bytes']:memory.append(after['peak_rss_bytes']/before['peak_rss_bytes'])
        summaries.append({'dataset':case['dataset'],'method':case['method'],'completed_measured_pairs':completed,'wall_ratios':wall,'median_wall_ratio':statistics.median(wall) if wall else None,'median_rss_ratio':statistics.median(memory) if memory else None})
    for name,path in engines.items():
        if inventories[name]!={'path':str(path),'sha256':sha(path),'libraries':libraries(path,env)}:raise RuntimeError('Engine inventory changed')
    result={'planned':len(rows),'statuses':dict(collections.Counter(r['status'] for r in rows)),'scientific_differences':differences,'cells':summaries};dump(o.directory/'summary.json',result);print(json.dumps(result),flush=True)
    return int(bool(differences) or any(r['status']!='success' for r in rows))
if __name__=='__main__':raise SystemExit(main())
