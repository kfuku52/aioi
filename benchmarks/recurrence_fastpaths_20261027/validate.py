"""Native differential transcripts before any candidate timing."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

from run import ROOT,BASE,f

p=argparse.ArgumentParser();p.add_argument('variant');o=p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
out=BASE/'validation'/o.variant;out.mkdir(parents=True,exist_ok=False)
commands={}
for mode in (['verify','batch_driver'] if o.variant=='c' else ['verify']):
    baseline=BASE/'engines/baseline'/mode;candidate=BASE/'engines'/o.variant/mode
    args=['verify'] if mode=='batch_driver' else []
    records={}
    for v,b in [('baseline',baseline),(o.variant,candidate)]:
        folder=out/(mode+'-'+v);command=[str(b),*args]
        record=dict(command=command,engine=f.engine(b),measurement=f.execute(command,folder,time.perf_counter()+180))
        record['inventory']=f.inventory(folder);record['status']=record['measurement']['status'];records[v]=record
    a=out/(mode+'-baseline')/'stdout.log';b=out/(mode+'-'+o.variant)/'stdout.log'
    aa=a.read_bytes();bb=b.read_bytes();same=aa==bb
    entry=dict(records=records,exact_transcript=same,baseline_bytes=len(aa),candidate_bytes=len(bb),
        baseline_sha256=f.sha(a),candidate_sha256=f.sha(b),
        baseline_summary=aa.decode().splitlines()[-1],candidate_summary=bb.decode().splitlines()[-1])
    if not same:entry['first_differing_byte']=next((i for i,(x,y) in enumerate(zip(aa,bb)) if x!=y),min(len(aa),len(bb)))
    commands[mode]=entry;f.dump(out/'summary.json',commands)
    print(mode,'exact=',same,entry['baseline_summary'],entry['candidate_summary'],flush=True)
f.dump(out/'protocol.json',dict(script_sha256=f.sha(Path(__file__)),host=f.host(),
    sources={v:{name:f.sha(BASE/(v+'-source')/name) for name in f.read(BASE/'initial-source.json')} for v in ['baseline',o.variant]}))
if not all(e['exact_transcript'] and all(r['status']=='success' for r in e['records'].values()) for e in commands.values()):raise SystemExit(1)
