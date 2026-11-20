"""Verify family-level records and aggregate the registered extended search."""
from collections import Counter
import gzip
import json
from pathlib import Path
import numpy as np
from readout import OK,CONDS,f1
from paired import HERE,OUT,PREV,ARMS,endpoint,parse,summary,sha,triple


def main():
    manifest=json.loads((OUT/'run.json').read_text())
    for p in [Path(x) for x in manifest['paths']]+[HERE/'paired.py',HERE/'design.md',HERE/'search.cpp',
            PREV/'inputs.jsonl.gz',PREV/'audit.json',OUT/'families.jsonl.gz']:
        assert sha(p)==manifest['sha256'][p.name]
    with gzip.open(OUT/'families.jsonl.gz','rt') as f:rows={r['family']:r for r in map(json.loads,f)}
    with gzip.open(PREV/'inputs.jsonl.gz','rt') as f:cases={c['family']:c for c in map(json.loads,f)}
    assert cases.keys()==rows.keys() and len(rows)==432
    sectors=Counter((c['condition'],c['regime'],c['generator']) for c in cases.values())
    assert len(sectors)==48 and set(sectors.values())=={9}
    verified=0
    for k,c in cases.items():
        truth=summary(parse(c['truth_root']))
        assert set(map(len,c['fasta'].splitlines()[1::2]))=={1000}
        for a in ARMS:
            r=rows[k][a]
            if r['status'] not in OK:continue
            assert endpoint(r['tree'],truth)=={f:r[f] for f in ('rf','root')}
            if a in 'VN':
                assert r['T2']==triple(c['truth_T2'],r['calls'])
                assert (r['status']=='partial')==bool(r['capped'])
                assert abs(r['objective']-r['sequence']-r['reconciliation'])<1e-7
            verified+=1
    ext=json.loads((OUT/'extended.json').read_text())['results']
    pair={(r['family'],r['arm']):r for r in ext}
    eligible={k for k,r in rows.items() if any(r[a].get('capped') for a in 'VN')}
    assert pair.keys()=={(k,a) for k in eligible for a in 'VN'}
    sensitivity={}
    for cond in ('all',*CONDS):
        group=[r for r in rows.values() if (r['condition']==cond or cond=='all') and all(r[a]['status'] in OK for a in ARMS)]
        z={}
        for a in 'VN':
            rr=[pair.get((r['family'],a),r[a]) for r in group]
            counts=np.array([s['T2'] for s in rr]).sum(0)
            z[a]=dict(root_correct=sum(s['root'] for s in rr),rf=float(np.mean([s['rf'] for s in rr])),
                      F1=float(f1(counts)),T2=counts.tolist(),
                      changed_unrooted=sum(summary(parse(r[a]['tree']))[2]!=summary(parse(s['tree']))[2] for r,s in zip(group,rr)),
                      still_capped=sum(s['capped'] for s in rr))
        sensitivity[cond]=z
    sources={p.name:sha(p) for p in sorted(HERE.iterdir()) if p.suffix in ('.md','.py','.cpp')}
    files={p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='audit.json'}
    (OUT/'audit.json').write_text(json.dumps(dict(verified_trees=verified,extended_families=len(eligible),
        sensitivity=sensitivity,artifacts=files,source=sources),indent=2)+'\n')


if __name__=='__main__': main()
