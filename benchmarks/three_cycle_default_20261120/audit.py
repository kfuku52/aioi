"""Check the archived panel against the independent truth and the pre-adoption scores."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import numpy as np

from replay import OUT, PANEL, sha
from confirm import parse, summary, triple


def interval(rows,contribution):
    cells=defaultdict(list)
    for r in rows: cells[r['generator'],r['regime'],r['condition']].append(contribution(r))
    rng=np.random.default_rng(202611202)
    values=np.zeros(4000)
    for k in sorted(cells):
        sample=np.array(cells[k])
        values+=rng.choice(sample,size=(len(values),len(sample)),replace=True).sum(axis=1)
    return (np.percentile(values,[2.5,97.5])/len(rows)).tolist()


def main():
    def load(d,name):
        return {r['family']:r for r in map(json.loads,gzip.open(d/name,'rt'))}
    cases=load(PANEL,'cycles.jsonl.gz')
    old=load(PANEL,'cycles-results.jsonl.gz')
    actual=load(OUT,'families.jsonl.gz')
    assert actual.keys()==cases.keys()==old.keys() and len(actual)==540
    tp=fp=fn=0
    for k,r in actual.items():
        assert r['status']=='success'
        before=old[k]['methods']['aioi_DTLX']
        assert r['primary']==before['root']
        assert r['new']==old[k]['fixed']['three']['root'] and r['old']==old[k]['fixed']['one']['root']
        assert r['edges']==2*len(cases[k]['mapping'])-3
        a,b,c=triple(cases[k]['truth_T2'],before['mixed'])
        tp+=a;fp+=b;fn+=c
    rows=list(actual.values())
    strata=[('all',rows),('alternate',[r for r in rows if r['condition'].startswith('alternate')])]
    result=dict(panel_sha256=sha(OUT/'families.jsonl.gz'),primary=sum(r['primary'] for r in rows),
                mixed_T2=dict(TP=tp,FP=fp,FN=fn,F1=2*tp/(2*tp+fp+fn)),contrasts={})
    for k,subset in strata:
        diff=lambda r:r['new']-r['old']
        result['contrasts'][k]=dict(n=len(subset),gained=sum(diff(r)>0 for r in subset),
                                     lost=sum(diff(r)<0 for r in subset),
                                     mean=float(np.mean([diff(r) for r in subset])),
                                     paired_stratified_95_ci=interval(subset,diff))
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    main()
