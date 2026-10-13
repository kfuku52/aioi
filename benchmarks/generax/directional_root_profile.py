"""Separate instrumentation runs; never pool these with primary timings."""
import argparse,json,time
from pathlib import Path
from directional_root_study import ROOT,KERNEL,read,dump,frozen,scale_command
from fair_compare import execute

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base);rows=[]
    for ns,ng in [(1000,100),(1000,1000)]:
        for policy in ['baseline','reuse']:
            folder=base/'profiles'/f'kernel-{ns}-{ng}-{policy}'
            r=execute([str(KERNEL),policy,str(ns),str(ng),'32','1'],folder,time.perf_counter()+60)
            r.update(kind='kernel',species=ns,genes=ng,policy=policy)
            if r['exit_code']==0:r['kernel']=json.loads((folder/'stdout.log').read_text());r['profile']=r['kernel']['profile']
            dump(folder/'result.json',r);rows.append(r)
    c=next(c for c in read(base/'scales.json') if c['id']=='s1000-g1000-balanced')
    for method in ['baseline','directional']:
        folder=base/'profiles'/('cli-'+method)
        r=execute(scale_command(c,method,folder)+['--profile-timing',str(folder/'timing.json')],folder,time.perf_counter()+60)
        r.update(kind='CLI',case=c['id'],method=method)
        if r['exit_code'] in [0,6]:r['profile']=read(folder/'timing.json');r['record']=read(folder/'aioi.run.json')
        dump(folder/'result.json',r);rows.append(r)
    for r in rows:
        if 'profile' not in r:continue
        q=r['profile']['phases'];assert abs(sum(x['exclusive_seconds'] for x in q.values())-q['run']['inclusive_seconds'])<1e-6
    dump(base/'profile-results.json',rows);frozen(base);print(json.dumps(dict(profiles=len(rows),statuses=[r['status'] for r in rows])),flush=True)

if __name__=='__main__':main()
