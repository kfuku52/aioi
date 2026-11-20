"""Independent marked one-tip generating function, plus inventory/score checks."""
import csv
import gzip
import math
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
from histories import BASE, OLD, OUT, lines, run, sha, triple


def marked_sampler(probe):
    t,l=.6,.7
    s=1/(1+t+l)
    pt=t*s
    pl=l*s
    extinct=2*pl/(1+math.sqrt(1-4*pt*pl))
    stay=1-pt*extinct
    move=pt*extinct
    root_weight=extinct/(1+l)
    # Count a B boundary at B->A, or the root speciation with B missing.
    # Unreported donor-only transfers keep the lineage at its donor.
    def generating(z):
        m=np.array([[stay,-move],[-z*move,stay]])
        tip=np.linalg.solve(m,[s,0])
        derivative=np.linalg.solve(m,[0,move*tip[0]])
        root=root_weight*(z*tip[0]+tip[1])
        slope=root_weight*(tip[0]+z*derivative[0]+derivative[1])
        return (root+tip.sum())/3,(slope+derivative.sum())/3
    zero,one=generating(0)
    mass=generating(1)[0]
    expected=[1-zero/mass,1-(zero+one)/mass]
    state=dict(species_tree='(A,B);',gene_tree='g;',detection={'A':1,'B':1},mapping={'g':'A'},
               duplication=0,transfer=t,loss=l,eta=0,origin='uniform',ascertainment=True)
    n=32768
    sim=run(probe,dict(state=state,seed=1701004,draws=n))
    observed=np.array(sim['votes']['[["g"],["B"]]'][:2])/n
    for a,b in zip(expected,observed,strict=True):
        assert abs(a-b)<5*math.sqrt(a*(1-a)/n)+1/n
    return dict(draws=n,exact=expected,empirical=observed.tolist())


def main(probe):
    main_rows=list(lines(OUT/'confirmation.jsonl.gz'))
    with gzip.open(BASE/'family-metrics.csv.gz','rt') as f:
        original={r['family']:r for r in csv.DictReader(f) if r['panel']=='main' and r['method']=='aioi_DTLX'}
    for r in main_rows:
        a=original[r['family']]
        for k,values in [('Lobs',triple(r['truth_L'],r['base_L'])),('T2',r['base_T2'])]:
            assert values==[int(a[f'{k}_{i}']) for i in ('tp','fp','fn')]
    old=list(lines(OUT/'selection.jsonl.gz'))
    audit=list(lines(OUT/'selection-audit.jsonl.gz'))
    assert len({r['seed'] for r in old})==len(old)==len(audit)==128
    for r,q in zip(old,audit,strict=True):
        assert r['seed']==q['seed'] and r['filtered']==q['filtered'] and r['nonempty']==q['nonempty']
        for inp,rep in zip(r['inputs'],q['inputs'],strict=True):
            for key in ['species','gene','mapping']:assert inp[key]==rep[key]
    report=dict(sampler=marked_sampler(probe),baseline_family_scores_verified=len(main_rows),
                matched_selection_pairs=len(old),oracle_status=dict(Counter(r.get('oracle_status') for r in main_rows if r['oracle_planned'])),
                probe_sha256=sha(Path(probe)),archive_sha256={
                    str(p.parent.name+'/'+p.name):sha(p) for p in
                    [OLD/'inputs.json.gz',OLD/'results.jsonl.gz',OLD/'protocol.json',
                     BASE/'protocol.json',BASE/'inputs.jsonl.gz',BASE/'family-metrics.csv.gz']},
                inventories={p.name:sha(p) for p in sorted(OUT.glob('*.gz'))})
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['sampler'])

if __name__=='__main__':main(sys.argv[1])

