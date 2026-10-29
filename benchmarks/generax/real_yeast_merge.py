"""Untimed parallel inventory verification; preserves the original merge format.

Every original byte/key check remains. No inference command or frozen execution
source is changed. Pilot output must be byte-identical to the original merge.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fair_compare as f
from real_yeast_run import METHODS
from real_yeast_data import stamp


def merge(base,phase,output=None):
    p=f.read(base/'protocol.json');target=base/'execution'/phase
    for name,h in p['pipeline_sha256'].items():assert f.sha(Path(__file__).parent/name)==h,name
    data=[d for d in p['datasets'] if d['phase']==phase]
    rows=[r for path in sorted((target/'family-results').iterdir()) for r in f.read(path)]
    expected=len(data)*7*(8 if phase=='pilot' else 11);assert len(rows)==expected
    profiles=['full']+['cv'+str(k) for k in range(5)]+['alternative','drop']
    keys={(d['family'],profile,m,rep) for d in data for profile in profiles for m in METHODS
          for rep in ((0,) if phase=='pilot' or profile!='full' else (-1,0,1,2))}
    assert {(r['family'],r['profile'],r['method'],r['repetition']) for r in rows}==keys
    def check(r):
        assert f.digest(r['key'])==r['key_sha256']
        assert f.inventory(Path(r['measurement']['folder']))==r['inventory']
        return len(r['inventory'])
    with ThreadPoolExecutor(max_workers=8) as pool:files=list(pool.map(check,rows))
    dest=output or target;dest.mkdir(parents=True,exist_ok=True)
    if (dest/'results.json').exists():assert f.read(dest/'results.json')==rows
    f.dump(dest/'results.json',rows)
    f.dump(dest/'completion.json',dict(status='complete',rows=len(rows),expected=expected,
        statuses=dict(Counter(r['measurement']['status'] for r in rows)),finished_at=stamp()))
    proof=dict(status='passed',rows=len(rows),output_files=sum(files),all_original_inventory_and_key_checks_retained=True,
        inventory_workers=8,inference_commands_changed=False,results_sha256=f.sha(dest/'results.json'),script_sha256=f.sha(Path(__file__)))
    if phase=='pilot' and output is not None:
        assert (dest/'results.json').read_bytes()==(target/'results.json').read_bytes()
        proof['byte_identical_to_original_serial_merge']=True
    f.dump(dest/'merge-verification.json',proof);print(proof,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--phase',choices=['pilot','confirmation'],default='confirmation');p.add_argument('--output',type=Path)
    a=p.parse_args();merge(a.directory.resolve(),a.phase,a.output.resolve() if a.output else None)
