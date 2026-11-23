"""Conditional event-direction sensitivity on the nine public, frame-compatible grass loci."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import tempfile
import zipfile
from run import OUT,HERE,records,sha,invoke,explore
from panel import RATE_NAMES,inputs,save

def one(task):
    binary,c,order=task
    row=dict(family=c['family'],type=c['type'],condition=c['condition'],order=order,arms={})
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);args=inputs(d,c)
        status,doc,cost=invoke(binary,['evaluate',*args,'--parameter-mode','ml','--x-rate','auto','--root-support','off',
            '--event-support','off','--support-draws','0','--traceback-mode','off'],d,'fit')
        row.update(fit_status=status,fit_cost=cost)
        if status!='success':
            row['detail']=doc if isinstance(doc,str) else doc['search']['stop_reason']
            return row
        s=doc['reconciliation_state'];m=doc['model']
        row['fit']=f=dict(tree=s['gene_tree'],dtl={k:s[k] for k in RATE_NAMES},eta=s['eta'],rates=m['category_rates'],
                          weights=m['category_weights'],codon=m.get('codon_composition'),omega=m.get('omega'),
                          kappa=m['kappa'],ll=doc['scores']['log_sequence'])
    for arm in order:
        with tempfile.TemporaryDirectory() as tmp:
            row['arms'][arm]=explore(binary,c,f,arm,Path(tmp))
    if all(a['status']=='success' for a in row['arms'].values()):
        assert row['arms']['auto']['common_sha']==row['arms']['joint']['common_sha']
    return row

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path)
    binary=p.parse_args().binary.resolve();receipt=json.loads((OUT/'receipt.json').read_text())
    ip=OUT/'inputs.jsonl.gz';assert (sha(binary),sha(ip))==(receipt['binary'],receipt['inputs'])
    docs=OUT.parent
    sources={}
    for path in (docs/'natural-hgt-20261111/pilot-inputs.zip',docs/'natural-hgt-heldout-controls-20261112/inputs.zip'):
        with zipfile.ZipFile(path) as z:
            for r in json.loads(z.read('grass/manifest.json'))['families']:
                tree=z.read(f"grass/{r['family']}/initial.nwk")
                assert hashlib.sha256(tree).hexdigest()==r['inputs']['initial.nwk']
                sources[r['family']]=tree.decode()
    rows=[dict(c,initial=sources[c['family']]) for c in records(ip) if c['matched'] and c['condition'].startswith('grass_')]
    assert len(rows)==27
    rng=random.Random(221198);rng.shuffle(rows)
    tasks=[]
    for c in rows:
        arms=['auto','joint'];rng.shuffle(arms);tasks.append((binary,c,arms))
    path=OUT/'grass-fixed-results.jsonl.gz'
    with ThreadPoolExecutor(8) as pool:save(path,pool.map(one,tasks))
    (OUT/'grass-fixed-receipt.json').write_text(json.dumps(dict(binary=sha(binary),inputs=sha(ip),results=sha(path),
        design=sha(HERE/'grass-fixed-design.md'),script=sha(__file__)),indent=2)+'\n')
