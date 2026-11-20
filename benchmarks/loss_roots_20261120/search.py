"""Reuse the frozen confirmation six-method runner, disabling the integrated loss report for timing."""
from common import OUT,HERE,lines,read,save_rows,sha,write
from fit import search,exclusive
import fit
from latest_six_refresh import METHODS,command as original
from concurrent.futures import ThreadPoolExecutor
import random

def search_command(case,method,engine,cfg,dest):
    args=original(case,method,engine,cfg,dest)
    if method.startswith('aioi'): args+=['--loss-support-draws','0']
    return args

def run():
    p=read(OUT/'protocol.json')
    assert sha(OUT/'inputs.jsonl.gz')==p['input_sha256'] and sha(HERE/'design.md')==p['design_sha256']
    for e in p['engines'].values():
        assert sha(__import__('pathlib').Path(e['path']))==e['executable_sha256']
        assert all(sha(__import__('pathlib').Path(k))==v for k,v in e['libraries'].items())
    cases=list(lines(OUT/'inputs.jsonl.gz'))
    random.Random(2026112004).shuffle(cases)
    fit.command=search_command
    fingerprint=[sha(OUT/'protocol.json'),sha(HERE/'search.py'),sha(HERE.parent/'manuscript_confirmation_20261119/fit.py')]
    with exclusive(OUT/'search.lock'),ThreadPoolExecutor(8) as pool:
        for start in range(0,len(cases),40):
            group=cases[start:start+40]; path=OUT/f'fits-{start//40:02}.jsonl.gz'; receipt=path.with_suffix('.receipt.json')
            if path.exists() and receipt.exists():
                assert read(receipt)==dict(inputs=fingerprint,content=sha(path));continue
            block=[r for rows in pool.map(lambda t:search(t[1],t[0],p),enumerate(group,start)) for r in rows]
            assert len(block)==len(group)*6 and {(r['family'],r['method']) for r in block}=={(c['family'],m) for c in group for m in METHODS}
            save_rows(path,block);write(receipt,dict(inputs=fingerprint,content=sha(path)))
            print(start+len(group),flush=True)

if __name__=='__main__':run()
