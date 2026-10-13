"""Opt-in fine solver diagnostics, separate from primary unprofiled timings."""
import argparse, json, time
from pathlib import Path
from solver_layout_study import ROOT, EXE, KERNELS, frozen, read, dump
from fair_compare import execute

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base);rows=[]
    for ns in [50,100,500,1000]:
        folder=base/'profiles'/f's{ns}-g16'
        if (folder/'result.json').exists():r=read(folder/'result.json')
        else:
            r=execute([str(KERNELS['layout']),str(ns),'16','0','1','1'],folder,time.perf_counter()+60)
            r.update(species=ns,genes=16)
            if r['exit_code']==0:
                k=json.loads((folder/'stdout.log').read_text());v=k['profile'];phases=v['phases'];c=v['counters']
                assert abs(sum(x['exclusive_seconds'] for x in phases.values())-phases['run']['inclusive_seconds'])<1e-6
                assert c['dtl_recipient_calls']==phases['dtl_recipient_aggregation']['calls']
                assert c['dtl_iterative_iterations']>=c['dtl_iterative_solves']
                r['kernel']=k
            dump(folder/'result.json',r)
        rows.append(r);dump(base/'profile-results.json',rows)
        print(json.dumps(dict(stage='profile',species=ns,status=r['status'],seconds=r['wall_seconds'])),flush=True)
    frozen(base)

if __name__=='__main__':main()
