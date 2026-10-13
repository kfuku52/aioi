"""Complete CLI and current-core explicit/positive reference profiles, separate from primary timings."""
import argparse,json,time
from pathlib import Path
from final_aggregation_study import ROOT,KERNEL,read,dump,frozen,scale_command
from fair_compare import execute

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base);rows=[]
    for ns,ng in [(50,1000),(500,100),(1000,100)]:
        for policy in ['explicit','positive']:
            folder=base/'profiles'/f'kernel-{ns}-{ng}-{policy}'
            r=execute([str(KERNEL),policy,str(ns),str(ng),'1'],folder,time.perf_counter()+60);r.update(kind='kernel',species=ns,genes=ng,policy=policy)
            if r['exit_code']==0:r['kernel']=json.loads((folder/'stdout.log').read_text());r['profile']=r['kernel']['profile']
            dump(folder/'result.json',r);rows.append(r)
    cases={c['id']:c for c in read(base/'scales.json')}
    for name in ['s50-g1000-balanced','s500-g100-balanced','s1000-g100-balanced']:
        c=cases[name];folder=base/'profiles'/('cli-'+name)
        r=execute(scale_command(c,'positive',folder)+['--profile-timing',str(folder/'timing.json')],folder,time.perf_counter()+60);r.update(kind='CLI',case=name)
        if r['exit_code'] in [0,6]:r['profile']=read(folder/'timing.json')
        dump(folder/'result.json',r);rows.append(r)
    for r in rows:
        if 'profile' not in r:continue
        p=r['profile']['phases'];assert abs(sum(x['exclusive_seconds'] for x in p.values())-p['run']['inclusive_seconds'])<1e-6
    dump(base/'profile-results.json',rows);frozen(base);print(json.dumps(dict(profiles=len(rows),statuses=[r['status'] for r in rows])),flush=True)

if __name__=='__main__':main()
