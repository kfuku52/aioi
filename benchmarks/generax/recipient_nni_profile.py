"""Post-primary profiles and NNI generation isolation, serial fresh processes."""
import argparse,json,time
from pathlib import Path
from recipient_nni_study import ROOT,KERNEL,read,dump,frozen,scale_command
from fair_compare import execute

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base);rows=[]
    for ns,ng in [(1000,100),(1000,1000)]:
        for policy in ['legacy','fast']:
            folder=base/'profiles'/f'kernel-{ns}-{ng}-{policy}'
            r=execute([str(KERNEL),policy,str(ns),str(ng),'32','1'],folder,time.perf_counter()+60);r.update(kind='kernel',species=ns,genes=ng,policy=policy)
            if r['exit_code']==0:r['kernel']=json.loads((folder/'stdout.log').read_text());r['profile']=r['kernel']['profile']
            dump(folder/'result.json',r);rows.append(r)
    c=next(c for c in read(base/'scales.json') if c['id']=='s1000-g1000-balanced')
    for method in ['baseline','fast']:
        folder=base/'profiles'/('full-cli-'+method);args=scale_command(c,method,folder);args[args.index('--max-evaluations')+1]='1998'
        r=execute(args+['--profile-timing',str(folder/'timing.json')],folder,time.perf_counter()+60);r.update(kind='CLI',case=c['id'],method=method)
        if r['exit_code'] in [0,6]:r['profile']=read(folder/'timing.json');r['record']=read(folder/'aioi.run.json')
        dump(folder/'result.json',r);rows.append(r)
    for r in rows:
        if 'profile' not in r:continue
        q=r['profile']['phases'];assert abs(sum(x['exclusive_seconds'] for x in q.values())-q['run']['inclusive_seconds'])<1e-6
    nni=[];exe=ROOT/'build-recipient-nni/aioi_nni_stream_benchmark'
    for mode in ['prefix','all']:
        for method in ['legacy','stream']:
            folder=base/'nni-isolation'/f'{mode}-{method}'
            r=execute([str(exe),method,'1000','balanced',mode,'2'],folder,time.perf_counter()+60);r.update(mode=mode,method=method)
            if r['exit_code']==0:r['kernel']=json.loads((folder/'stdout.log').read_text())
            dump(folder/'result.json',r);nni.append(r)
    for mode in ['prefix','all']:
        pair=[r for r in nni if r['mode']==mode]
        assert all(r['exit_code']==0 for r in pair)
        assert pair[0]['kernel']['checksum']==pair[1]['kernel']['checksum'] and pair[0]['kernel']['visited']==pair[1]['kernel']['visited']
    dump(base/'profile-results.json',rows);dump(base/'nni-results.json',nni);frozen(base)
    print(json.dumps(dict(profiles=len(rows),statuses=[r['status'] for r in rows],nni_pairs=2)),flush=True)

if __name__=='__main__':main()
