#!/usr/bin/env python3
"""Alternating fixed-work comparisons with full attempt and output inventories."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import statistics
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'generax'))
import fair_compare as fair
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('before','after','directory'):p.add_argument('--'+flag,type=Path,required=True)
    args=p.parse_args()
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    out=args.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    protocol=json.loads((HERE/'cells.json').read_text())
    engines={'baseline':args.before.resolve(),'candidate':args.after.resolve()}
    identities={k:dict(path=str(v),sha256=sha(v),engine_inventory=fair.engine(v)) for k,v in engines.items()}
    dump(out/'protocol.json',dict(registration=protocol,registration_sha256=sha(HERE/'cells.json'),
         driver_sha256=sha(__file__),probe_sha256=sha(HERE/'probe.cpp'),host=platform.uname()._asdict(),
         engines=identities,inference_host=fair.host(),helper_sha256=sha(HERE.parent/'generax/fair_compare.py'),
         limitation='External host activity uncontrolled; study commands serialized.'))
    rows=[];summaries=[]
    for number,cell in enumerate(protocol['cells']):
        for rep in range(-protocol['warmups'],protocol['repetitions']):
            pair=[]
            for variant in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
                stem=f'{number:02d}-{rep}-{variant}'
                command=[str(engines[variant]),*map(str,cell)]
                measurement=fair.execute(command,out/stem,time.perf_counter()+protocol['timeout_seconds'])
                stdout=(out/stem/'stdout.log').read_text();stderr=(out/stem/'stderr.log').read_text()
                (out/(stem+'.stdout')).write_text(stdout);(out/(stem+'.stderr')).write_text(stderr)
                rss=re.search(r'(\d+)\s+maximum resident set size',stderr)
                owned=re.search(r'model_owned_working_bytes=(\d+)',stderr)
                times=re.search(r'([\d.]+)\s+real\s+([\d.]+)\s+user\s+([\d.]+)\s+sys',stderr)
                row=dict(cell=number,workload=cell,repetition=rep,variant=variant,command=command,status=measurement['status'],
                         exit_code=measurement['exit_code'],wall_seconds=measurement['wall_seconds'],measurement=measurement,
                         peak_rss_bytes=int(rss[1]) if rss else None,
                         model_owned_working_bytes=int(owned[1]) if owned else None,
                         user_seconds=float(times[2]) if times else None,
                         system_seconds=float(times[3]) if times else None,
                         stdout_sha256=hashlib.sha256(stdout.encode()).hexdigest())
                rows.append(row);pair.append(row);dump(out/'samples.json',rows)
            if all(r['status']=='success' for r in pair) and pair[0]['stdout_sha256']!=pair[1]['stdout_sha256']:
                dump(out/'mismatch.json',pair);raise SystemExit('Fixed-work scientific checksum mismatch')
        measured=[r for r in rows if r['cell']==number and r['repetition']>=0]
        summary=dict(cell=cell,statuses={v:{s:sum(r['status']==s for r in measured if r['variant']==v)
                     for s in ('success','partial','failed','timeout')} for v in engines})
        for field in ('wall_seconds','peak_rss_bytes','model_owned_working_bytes','user_seconds','system_seconds'):
            values={v:[r[field] for r in measured if r['variant']==v and r['status']=='success' and r[field] is not None] for v in engines}
            summary[field]={v:statistics.median(x) if x else None for v,x in values.items()}
            a,b=(summary[field][v] for v in engines)
            summary[field]['relative_change']=b/a-1 if a and b else None
        summary['exact_stdout_pairs']=sum(len({r['stdout_sha256'] for r in measured if r['repetition']==rep})==1
                                          for rep in range(protocol['repetitions']))
        summaries.append(summary);dump(out/'summary.json',summaries)
        rss=summary['peak_rss_bytes']
        change=lambda value:'n/a' if value is None else f'{100*value:+.1f}%'
        mib=lambda value:'missing' if value is None else f'{value/2**20:.3f}'
        print(f"cell{number} {cell}: RSS {mib(rss['baseline'])}->{mib(rss['candidate'])}MiB; "
              f"wall {change(summary['wall_seconds']['relative_change'])}; CPU {change(summary['user_seconds']['relative_change'])}; "
              f"exact {summary['exact_stdout_pairs']}/5; statuses {summary['statuses']}",flush=True)
    assert all(sha(path)==identities[v]['sha256'] for v,path in engines.items())
    assert all(fair.engine(path)==identities[v]['engine_inventory'] for v,path in engines.items())
if __name__=='__main__':main()
