"""Validate the archived six-arm execution keys and exact measurement inventory."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import fit

def main():
    p=fit.BASE
    assert all(fit.sha(p/k)==v for k,v in fit.DIGESTS.items())
    def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    old_runner=fit.HERE.parent/'manuscript_confirmation_20261119/fit.py'
    key=digest(dict(protocol=fit.sha(p/'protocol.json'),runner=fit.sha(old_runner),order_seed=2026111909))
    with gzip.open(p/'family-metrics.csv.gz','rt') as f:
        rows={(r['family'],r['method']):r for r in csv.DictReader(f)}
    assert len(rows)==9600
    seen=set();blocks=[]
    for path in sorted(p.glob('fits-*.jsonl.gz')):
        receipt=json.loads(path.with_suffix('.receipt.json').read_text())
        assert receipt==dict(key=key,digest=fit.sha(path),rows=240)
        with gzip.open(path,'rt') as f:
            count=0
            for raw in map(json.loads,f):
                k=(raw['family'],raw['method']);assert k not in seen;seen.add(k)
                row=rows[k];assert raw['status']==row['status']=='success'
                assert float(row['wall'])==raw['wall_seconds'] and float(row['cpu'])==raw['cpu_seconds']
                assert float(row['rss'])==raw['process_peak_rss_bytes']/2**20
                count+=1
            assert count==240
        blocks.append(dict(file=path.name,digest=receipt['digest']))
    assert seen==set(rows) and len(blocks)==40
    report=dict(execution_key=key,archived_blocks=blocks,verified_method_family_pairs=len(seen),
                input_and_score_hashes=fit.DIGESTS,matched_wall_cpu_rss=True)
    (fit.OUT/'six-inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified all',len(seen),'original method-family keys and their wall, CPU and RSS.')
if __name__=='__main__':main()
