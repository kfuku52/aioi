"""Seven warmed evaluations per process; alternating sequential old/new binaries."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
import numpy as np
from readout import OUT,bootstrap
def main(old,new):
    seen=set();rows=[]
    with gzip.open(OUT/'inputs.jsonl.gz','rt') as f, TemporaryDirectory() as tmp:
        d=Path(tmp)
        for line in f:
            c=json.loads(line)
            cell=c['regime'],c['generator'],c['condition']
            if cell in seen:continue
            seen.add(cell);(d/'tree').write_text(c['truth_root']);(d/'fa').write_text(c['fasta'])
            values={}
            for prog in ((old,new) if len(rows)%2 else (new,old)):
                values[prog]=np.array(subprocess.check_output([prog,d/'tree',d/'fa'],text=True).split(),dtype=float)
            a,b=values[old],values[new]
            diff=np.max(np.abs(a[1:]-b[1:]))
            assert diff<1e-7
            rows.append(dict(family=c['family'],regime=c['regime'],generator=c['generator'],old=a[0],new=b[0],max_error=diff))
    assert len(rows)==48
    w=np.array([[r['old'],r['new']] for r in rows])
    take=bootstrap(rows);v=w[take].sum(axis=1)
    ratio=lambda v:100*(v[...,1]/v[...,0]-1)
    result=dict(rows=rows,wall_median_ms=(1000*np.median(w,axis=0)).tolist(),change_percent=ratio(w.sum(axis=0)),
                paired_ci=np.quantile(ratio(v),[.025,.975]).tolist())
    (OUT/'kernel.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['change_percent'],result['paired_ci'])
if __name__=='__main__':main(*sys.argv[1:])
