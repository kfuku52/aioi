"""Complete CLI phase attribution, separate from primary unprofiled comparisons."""
import argparse, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from solver_layout_study import read,dump,sha,frozen,scale_command
from fair_compare import execute
p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base);rows=[]
cases={c['id']:c for c in read(base/'scales.json')}
for name in ['s50-g1000-balanced','s500-g100-balanced','s1000-g100-balanced']:
    c=cases[name];folder=base/'profiles'/('cli-'+name)
    args=scale_command(c,'layout',folder)+['--profile-timing',str(folder/'timing.json')]
    r=execute(args,folder,time.perf_counter()+60);r.update(case=name,helper_sha256=sha(Path(__file__)))
    if r['exit_code'] in [0,6]:
        r['profile']=read(folder/'timing.json');v=r['profile'];phases=v['phases']
        assert abs(sum(x['exclusive_seconds'] for x in phases.values())-phases['run']['inclusive_seconds'])<1e-6
        assert phases['final_verification']['calls']==1
        r['search']=read(folder/'aioi.run.json')['search']
    dump(folder/'result.json',r);rows.append(r);dump(base/'cli-profile-results.json',rows)
    print(json.dumps(dict(case=name,status=r['status'],seconds=r['wall_seconds'])),flush=True)
frozen(base)
