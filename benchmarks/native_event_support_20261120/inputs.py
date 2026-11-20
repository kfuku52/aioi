from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loss_roots_20261120'))
from common import BASE, OUT as OLD, ROOT, lines, read, save_rows, sha, write
from prepare import standard

OUT=ROOT/'docs/validation/native-event-support-20261120'

def generate(index):
    design=read(HERE.parent/'generax/rf_power_design_20261027.json')
    design['seeds']['master']=1460000000
    c=standard(design,*index)
    c['family']='eventroots-'+c['family']
    return c

if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        cases=list(pool.map(generate,[(g,r,i) for g in range(2) for r in range(6) for i in range(50)]))
    seeds={c['seed'] for c in cases}
    species={c['species'] for c in cases}
    assert len(seeds)==len(species)==600
    for archive in (BASE,OLD):
        path=archive/'inputs.jsonl.gz'
        assert sha(path)==read(archive/'protocol.json')['input_sha256']
        for c in lines(path):
            assert c['seed'] not in seeds and c['species'] not in species
    assert generate((1,5,49))==cases[-1]
    path=OUT/'inputs.jsonl.gz'
    save_rows(path,cases)
    write(OUT/'protocol.json',dict(n=600,master=1460000000,design_sha256=sha(HERE/'design.md'),
        input_sha256=sha(path),source_sha256=sha(HERE/'inputs.py'),
        generator_sha256=sha(HERE.parent/'manuscript_confirmation_20261119/prepare.py'),
        reference_protocol_sha256=sha(OLD/'protocol.json'),cfg=read(OLD/'protocol.json')['cfg']))
