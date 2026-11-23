"""Extend the sealed ape and avian three-arm comparisons to the six model order."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'empirical_ils_20261119'))
from ape_search import family
from external import one

V=HERE.parents[1]/'docs/validation'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def run(x):
    cohort,q,native,gen=x
    a=family((q,native),models=('DL','DLX'))['runs']
    b=one((q,gen),model='DL')['runs']
    return dict(cohort=cohort,id=q['id'],kind=q['kind'],aioi=a,GeneRax=b)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('aioi',type=Path);ap.add_argument('generax',type=Path)
    args=ap.parse_args(); binaries=[args.aioi.resolve(),args.generax.resolve()]
    ids=[sha(p) for p in binaries]
    tasks=[]; inventories={}
    for cohort,folder in [('apes','empirical-ils-20261119'),('birds','avian-ils-20261119')]:
        orig=json.loads((V/folder/'execution.json').read_text())
        old=orig['binary_sha256'] if cohort=='apes' else orig['binaries']
        assert ids==[old['aioi'],old.get('generax',old.get('GeneRax'))]
        arc=V/folder/'registry.zip'; inventories[cohort]=sha(arc)
        with ZipFile(arc) as z: data=json.loads(z.read('quartets.json'))
        tasks.extend((cohort,c,*map(str,binaries)) for c in data)
    random.Random(20261119).shuffle(tasks)
    out=V/'manuscript-length-20261119'
    (out/'marker-protocol.json').write_text(json.dumps(dict(binary_sha256=ids,registry_sha256=inventories,methods=['GeneRax DL','aioi DL','aioi DLX'],tasks=len(tasks),fixed='discordant only',wall=180,rss_gib=6,cpu=1),indent=2))
    with ThreadPoolExecutor(max_workers=4) as pool,gzip.open(out/'marker-completion.jsonl.gz','xt') as f:
        for i,row in enumerate(pool.map(run,tasks),1):
            f.write(json.dumps(row,separators=(',',':'))+'\n')
            if i%25==0: print(i,'/199',flush=True)
