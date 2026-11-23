"""Finish the general UNREST panel without repeating the twenty overlapping families."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys

from study import ARMS, HERE, OUT, PREV, ROOT, host, panel, records, run_arm, endpoint, sha, standard


def extend(aioi,probe):
    base=json.loads((OUT/'run.json').read_text())
    assert [sha(aioi),sha(probe),sha(HERE/'study.py'),sha(OUT/'families.jsonl.gz')]==[
        base[k] for k in ('cli','probe','driver','results')]
    source=ROOT/'docs/validation/unrest-root-20261120/general.jsonl.gz'
    assert sha(source)==json.loads((source.parent/'input-receipt.json').read_text())['new']
    previous={c['family'] for c in panel()}
    rows=records(source)
    cases=sorted((c for c in rows if c['family'] not in previous),key=lambda c:c['family'])
    assert len(cases)==100 and len({r['family'] for r in rows})==120
    design=json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    design['seeds']['master']=1423000000
    gtr={r['family']:r for r in records(PREV/'fixed-gtr.jsonl.gz')}
    for c in cases:
        original=standard(design,design['generators'].index(c['generator']),design['regimes'].index(c['regime']),
                          int(c['family'].split('-')[-1]))
        assert ('unrest-'+original['family'],original['seed'],original['true_tree'],original['species'],original['mapping'])==(
            c['family'],c['history_seed'],c['truth_root'],c['species'],c['mapping'])
        c['truth_T2']=original['truth']['T2']
    def run(job):
        i,c=job
        order=[(0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1)][i%4]
        r={k:c[k] for k in ('family','generator','condition','regime','truth_T2')}
        r.update(n=len(c['mapping']),nj=endpoint(c['truth_root'],c['initial']))
        r['arms']={ARMS[j]:run_arm(c,ARMS[j],gtr[c['family']],aioi,probe) for j in order}
        return r
    jobs=list(enumerate(cases));random.Random(63029).shuffle(jobs)
    output=OUT/'general-extra.jsonl.gz'
    statuses=Counter()
    with ThreadPoolExecutor(4) as pool,gzip.open(output.with_suffix('.pending'),'xt') as stream:
        for i,row in enumerate(pool.map(run,jobs),1):
            stream.write(json.dumps(row,separators=(',',':'))+'\n')
            statuses.update(v['status'] for v in row['arms'].values())
            if i%10==0:stream.flush();print(i,dict(statuses),flush=True)
    output.with_suffix('.pending').rename(output)
    (OUT/'general-run.json').write_text(json.dumps(dict(base=sha(OUT/'run.json'),host=host(),workers=4,
        design=sha(HERE/'general-design.md'),script=sha(Path(__file__)),results=sha(output),statuses=dict(statuses),
        input=sha(source),overlap=20,new_families=100),indent=2)+'\n')


if __name__=='__main__':extend(*map(Path,sys.argv[1:]))
