"""Collect delivered binaries and unchanged-output evidence from the standing comparison."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    return {(r['dataset'],r['method'],r['repetition']):r for r in json.loads(path.read_text())}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('builds',type=Path)
    p.add_argument('baseline',type=Path)
    p.add_argument('directory',type=Path)
    args=p.parse_args()
    d=args.directory
    release=args.builds/'release'
    current=release/'five-standing'
    result={}
    for phase in ('release','safety'):
        base=args.builds/phase
        receipt=json.loads((base/'delivery.json').read_text())
        assert receipt['status']=='pass'
        result[phase]={'binary':receipt['binary_sha256'],'manifest':receipt['source_manifest_sha256']}
        for stage in ('native-tests','reference-tests') if phase=='release' else ('native-tests',):
            log=(base/(stage+'.log')).read_text()
            count=int(re.search(r'100% tests passed, 0 tests failed out of (\d+)',log)[1])
            result[phase][stage]=count
    assert result['release']['manifest']==result['safety']['manifest']
    assert result['release']['binary']==json.loads((d/'receipt.json').read_text())['binary']
    assert result['release']['binary']==json.loads((d/'qualification.json').read_text())['native_sha256']
    verify=json.loads((d/'standing-verification.json').read_text())
    assert verify['rows']==560 and verify['statuses']=={'success':560} and verify['reused']==0
    old=rows(args.baseline/'results.json')
    new=rows(current/'results.json')
    assert old.keys()==new.keys() and len(new)==560
    keys=('status','tree_sha256','objective','metrics','eta','estimated_parameters','counted_evaluations','stop_reason')
    result['standing']={}
    for field in keys:
        pairs=[(old[k][field],new[k][field]) for k in new if field in old[k] or field in new[k]]
        result['standing'][field]=dict(equal=sum(a==b for a,b in pairs),compared=len(pairs))
    result['baseline_results_sha256']=sha(args.baseline/'results.json')
    summary=json.loads((current/'summary.json').read_text())
    (d/'standing-summary.json.gz').write_bytes(gzip.compress(json.dumps(summary,indent=2).encode(),mtime=0))
    (d/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['standing']))
    print([(m['method'],m['root_correct'],m['unrooted_rf_normalized'],m['wall_seconds']) for m in summary['methods']])

if __name__=='__main__':
    main()
