"""Time the external, pre-search GTR setup separately and verify its exact output."""
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys
import tempfile

from study import HERE,PREV,ROOT,OUT,panel,records,sha,write_inputs
from compare import iqfit


def main(binary):
    prior=ROOT/'docs/validation/unrest-root-20261120'
    assert sha(binary) in json.loads((prior/'root-run.json').read_text())['binaries'].values()
    gtr={r['family']:r for r in records(PREV/'fixed-gtr.jsonl.gz')}
    all_cases={r['family']:r for r in panel()+records(prior/'general.jsonl.gz')}
    assert len(all_cases)==220
    def fit(c):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);write_inputs(c,d)
            ll,rates,pi,cost=iqfit(d,binary,c['initial'],'GTR+FO',117,180)
            saved=gtr[c['family']]
            assert rates==saved['rates'] and [x/sum(pi) for x in pi]==saved['pi'] and ll==saved['ll']
            return dict(family=c['family'],cost=cost)
    items=list(all_cases.values());random.Random(91339).shuffle(items)
    path=OUT/'gtr-setup.jsonl.gz'
    with gzip.open(path.with_suffix('.pending'),'xt') as stream,ThreadPoolExecutor(4) as pool:
        for row in pool.map(fit,items):stream.write(json.dumps(row,separators=(',',':'))+'\n')
    path.with_suffix('.pending').rename(path)
    (OUT/'gtr-setup.json').write_text(json.dumps(dict(results=sha(path),binary=sha(binary),vectors=sha(PREV/'fixed-gtr.jsonl.gz'),
        script=sha(Path(__file__)),families=len(items),workers=4,threads=1),indent=2)+'\n')


if __name__=='__main__':main(Path(sys.argv[1]))
