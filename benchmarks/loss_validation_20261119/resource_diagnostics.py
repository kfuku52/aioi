"""Time independent fixed-tree diagnostics. Native phases only, excluding Python reductions."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import random
import signal
import statistics as stat
import tempfile
import time
import threading
import numpy as np
from histories import OUT, lines, records, sha, triple
from fair_compare import ENV


def timed(exe, request, folder):
    in_file,out_file,err_file=[folder/ext for ext in ('in','out','err')]
    in_file.write_text(json.dumps(request))
    actions=[(os.POSIX_SPAWN_OPEN,fd,str(p),mode,0o600) for fd,p,mode in
             [(0,in_file,os.O_RDONLY),(1,out_file,os.O_WRONLY|os.O_CREAT|os.O_TRUNC),
              (2,err_file,os.O_WRONLY|os.O_CREAT|os.O_TRUNC)]]
    t=time.monotonic_ns()
    pid=os.posix_spawn(exe,[exe],ENV,file_actions=actions,setpgroup=0)
    def expire():
        try:os.killpg(pid,signal.SIGKILL)
        except ProcessLookupError:pass
    timer=threading.Timer(120,expire);timer.start()
    try:_,status,u=os.wait4(pid,0);wall=(time.monotonic_ns()-t)/1e9
    finally:timer.cancel()
    assert os.waitstatus_to_exitcode(status)==0,err_file.read_text()
    j=json.loads(out_file.read_text())
    assert 'error' not in j,j.get('error')
    return j,dict(wall=wall,rss=u.ru_maxrss/2**20,cpu=u.ru_stime+u.ru_utime)


def paired(exe,item):
    name,kind,requests,original,truth=item
    stats=[[],[]]
    with tempfile.TemporaryDirectory(prefix='aioi-loss-kernel-') as td:
        folder=Path(td)
        for rep in range(3):
            for a in ((0,1) if (rep+sum(name.encode()))%2==0 else (1,0)):
                q=requests[a]
                j,cost=timed(exe,q,folder)
                if kind=='oracle':
                    assert triple(truth['Lobs'],j['baseline']['L'])==(
                        original['oracle_L'] if a else triple(truth['Lobs'],original['base_L']))
                    assert triple(truth['T2'],j['baseline']['T2'])==original['oracle_T2' if a else 'base_T2']
                else:
                    vals=[v['ll'] if v else None for v in j['grid']]
                    assert vals==original['ll_filtered']
                    if a:
                        from selection import probability
                        assert np.allclose([probability(h)['eligible'] for h in j['hist']],
                                           original['z_mc_filter'],rtol=1e-12,atol=1e-14)
                stats[a].append(cost)
    return dict(family=name,kind=kind,measures=stats)


def main(exe):
    checks=json.loads((OUT/'verification.json').read_text())
    assert sha(Path(exe))==checks['probe_sha256']
    original={r['family']:r for r in lines(OUT/'confirmation.jsonl.gz') if r.get('oracle_status')=='success'}
    tasks=[]
    for c,st,_ in records('confirmation'):
        f=c['family']
        if f not in original:continue
        fixed=dict(st,loss=.35)
        fixed.pop('log_reconciliation')
        tasks.append((f,'oracle',[dict(state=q,draws=0,seed=0) for q in [st,fixed]],original[f],c['truth']))
    for r in lines(OUT/'selection.jsonl.gz'):
        fixed=r['inputs'][1]
        tasks.append((str(r['index']),'selection',[dict(fixed,simulate=False),fixed],r,None))
    assert len(tasks)==520
    random.Random(2026112002).shuffle(tasks)
    for k in ['oracle','selection']:paired(exe,next(t for t in tasks if t[1]==k))
    with ThreadPoolExecutor(8) as pool:rows=list(pool.map(lambda x:paired(exe,x),tasks))
    with gzip.open(OUT/'resource-diagnostic-families.jsonl.gz','wt') as out:
        for r in rows:out.write(json.dumps(r,separators=(',',':'))+'\n')
    summary={}
    for k in ['oracle','selection']:
        data=[r for r in rows if r['kind']==k]
        summary[k]=dict(n=len(data))
        for metric in ['wall','cpu','rss']:
            v=np.array([[stat.median([x[metric] for x in rep]) for rep in r['measures']] for r in data])
            summary[k][metric]=dict(baseline_median=float(np.median(v[:,0])),candidate_median=float(np.median(v[:,1])),
                                    paired_median_delta=float(np.median(v[:,1]-v[:,0])))
    (OUT/'resource-diagnostics.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('probe');main(p.parse_args().probe)

