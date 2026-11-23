"""Check both NNI alternatives and all five midpoint roots on a quartet with a wrong start."""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from study import OUT, endpoint, sha, write_inputs


def main(release,sanitized):
    rng=random.Random(168381)
    x=rng.choices('ACGT',k=420)
    y=rng.choices('ACGT',k=420)
    sequences={name:''.join(rng.choice('ACGT') if rng.random()<.045 else v for v in states)
               for name,states in zip('abcd',(x,y,x,y))}
    case={'initial':'((a:.11,b:.08):.11,(c:.12,d:.09):.09);','species':'((a:1,c:1):1,(b:1,d:1):1);',
          'mapping':{k:k for k in sequences},'fasta':''.join(f'>{k}\n{v}\n' for k,v in sequences.items())}
    truth='((a,c),(b,d));'
    assert endpoint(truth,case['initial'])['rf']==1
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);write_inputs(case,d)
        (d/'gtr').write_text('.25 .25 .25 .25 1 1 1 1 1 1')
        for binary in [release,sanitized]:
            rows={}
            for arm in ('unrest','late','cycle'):
                out=subprocess.check_output([binary,*[d/k for k in ('tree','fa','species','map','gtr')],arm],
                    env={**os.environ,'UBSAN_OPTIONS':'halt_on_error=1','ASAN_OPTIONS':'halt_on_error=1'},text=True)
                scores,tree=out.splitlines()
                vals=list(map(float,scores.split()))
                assert vals[8:11]==[2,1,4] and endpoint(truth,tree)==dict(root=1,rf=0)
                if arm=='unrest':assert vals[12]%5==0 and vals[12]>=25
                rows[arm]=dict(moves=int(vals[9]),proposals=int(vals[10]),joint=vals[2]+vals[3],
                               fitted_midpoints=int(vals[12]),rf=0,root_correct=True)
            results[binary.name]=rows
    for arm in results[release.name]:
        assert abs(results[release.name][arm]['joint']-results[sanitized.name][arm]['joint'])<1e-6
    (OUT/'quartet.json').write_text(json.dumps(dict(binaries={p.name:sha(p) for p in [release,sanitized]},results=results),indent=2)+'\n')


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
