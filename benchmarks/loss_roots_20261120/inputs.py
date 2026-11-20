from concurrent.futures import ProcessPoolExecutor
from common import BASE, HERE, OUT, PRIOR, ROOT, lines, read, save_rows, sha, write
from prepare import standard
from fair_compare import engine, host
from pathlib import Path
from collections import Counter
from importlib.metadata import version
import argparse

def generate(indices):
    design=read(HERE.parent/'generax/rf_power_design_20261027.json')
    design['seeds']['master']=1320000000
    c=standard(design,*indices);c['family']='lossroots-'+c['family']
    return c

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('aioi',type=Path);args=parser.parse_args()
    old=read(BASE/'protocol.json')
    assert sha(BASE/'inputs.jsonl.gz')==old['input_sha256']
    used={c['seed'] for c in lines(BASE/'inputs.jsonl.gz')}
    path=OUT/'inputs.jsonl.gz'
    with ProcessPoolExecutor(4) as pool:
        cases=list(pool.map(generate,[(g,r,i) for g in range(2) for r in range(6) for i in range(50)]))
    assert len({c['seed'] for c in cases})==600 and all(c['seed'] not in used for c in cases)
    assert len({c['species'] for c in cases})==600
    assert generate((1,5,49))==cases[-1]
    save_rows(path,cases)
    engines={'aioi':engine(args.aioi.resolve()), 'GeneRax':engine(Path(old['engines']['GeneRax']['path']))}
    assert engines['aioi']['executable_sha256']==read(PRIOR/'native-checks.json')['binary_sha256']
    assert engines['GeneRax']['executable_sha256']==old['engines']['GeneRax']['executable_sha256']
    for f,h in old['source_hashes'].items(): assert sha(HERE.parent/'generax'/f)==h
    write(OUT/'protocol.json',dict(engines=engines,cfg=old['cfg'],host=host(),methods=old['methods'],engine_version=old['engine_version'],
        input_sha256=sha(path),prior_input_sha256=old['input_sha256'],design_sha256=sha(HERE/'design.md'),
        generator_sha256=sha(HERE.parent/'manuscript_confirmation_20261119/prepare.py'),
        source_hashes=old['source_hashes'],versions={k:version(k) for k in old['versions']},n=len(cases)))
    print(len(cases),flush=True)
