"""Rerun both arms in the prespecified union of capped families."""
import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import subprocess
from tempfile import TemporaryDirectory
from paired import HERE,OUT,PREV,PARAMETERS,inputs,measure,parse,summary,endpoint,public_fit,joint,key,triple,sha


def extend(item,binary,probe,cases):
    row,arm=item
    case=cases[row['family']]
    with TemporaryDirectory() as tmp:
        d=Path(tmp);paths=inputs(d,case)
        cost=measure([str(probe),*[paths[k] for k in ('initial','alignment','species','mapping')],arm],d/'out',d/'err')
        fields,tree=(d/'out').read_text().splitlines()
        nums=list(map(float,fields.split()))
        params=dict(zip(PARAMETERS,nums[4:8]))
        capped=bool(nums[10])
        assert 1<=nums[8]<=10 and capped==(nums[9]==10)
        assert abs(nums[0]-row[arm]['initial'])<1e-7 and nums[1]>=row[arm]['objective']-1e-7
        if not row[arm]['capped']:assert tree==row[arm]['tree'] and abs(nums[1]-row[arm]['objective'])<1e-7
        check,_=public_fit(binary,paths,d,tree,params,'roots')
        assert abs(joint(check,arm,len(case['mapping']))-nums[1])<1e-6
        fixed,_=public_fit(binary,paths,d,tree,params,'events')
        ev=fixed['outputs']['observable_event_support']
        assert ev['status']=='ok' and ev['threshold']==.35 and ev['seed']==0
        calls=[key(c['feature'][1:]) for c in ev['calls'] if c['feature'][0]=='T2']
        return dict(family=row['family'],arm=arm,sweeps=int(nums[8]),capped=capped,tree=tree,
                    objective=nums[1],T2=triple(case['truth_T2'],calls),cost=cost,
                    **endpoint(tree,summary(parse(case['truth_root']))))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('build',type=Path);ap.add_argument('scratch',type=Path)
    args=ap.parse_args()
    state=json.loads((OUT/'run.json').read_text())
    orig=HERE/'search.cpp'
    assert sha(orig)==state['sha256'][orig.name]
    src=orig.read_text()
    for before,after in [('i<3;++i','i<10;++i'),('capped=i==2','capped=i==9')]:
        assert src.count(before)==1
        src=src.replace(before,after)
    path=args.scratch/'extended.cpp';path.write_text(src)
    probe=args.scratch/'extended'
    lib=args.build/'lib'
    subprocess.run(['c++','-std=c++20','-O3','-DNDEBUG','-I'+str(HERE.parents[1]/'include'),str(path),
                    str(args.build/'libaioi_core.a'),str(lib/'libhmsbeagle.1.dylib'),'-Wl,-rpath,'+str(lib),'-o',str(probe)],check=True)
    with gzip.open(OUT/'families.jsonl.gz','rt') as f:rows=list(map(json.loads,f))
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f:cases={c['family']:c for c in map(json.loads,f)}
    pairs=[(r,a) for r in rows if any(r[k].get('capped') for k in 'VN') for a in 'VN']
    with ThreadPoolExecutor(6) as pool:
        result=list(pool.map(lambda x:extend(x,state['paths'][0],probe,cases),pairs))
    (OUT/'extended.json').write_text(json.dumps(dict(source=sha(path),binary=sha(probe),results=result),indent=2)+'\n')
    print('extended family-arm fits:',len(result),flush=True)
