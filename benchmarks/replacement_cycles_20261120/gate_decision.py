import gzip
import json
from collections import Counter
from inputs_study import OUT
from study import sha,triple

def main():
    path=OUT/'gate-results.jsonl.gz'
    assert json.loads((OUT/'gate-receipt.json').read_text())['results']==sha(path)
    rows=list(map(json.loads,gzip.open(path,'rt')))
    assert len(rows)==324 and all(r['status']=='success' for r in rows)
    summary={}
    for cond in ('vertical','replacement','additive'):
        group=[r for r in rows if r['condition']==cond]
        assert len(group)==108
        arms={}
        for arm in ['base','candidate']:
            t=Counter(); directions=positive=0
            for r in group:
                pred=r['base'] if arm=='base' else r['candidate']['calls']
                for i,v in enumerate(triple(r['truth_T2'],pred)):t[i]+=v
                positive+=bool(pred)
                tr=[json.loads(z)[2:] for z in r['truth_T2']]
                directions+=any(json.loads(z)[2:] in tr for z in pred)
            tp,fp,fn=[t[i] for i in range(3)]
            arms[arm]=dict(T2=[tp,fp,fn],direction=directions,positive=positive,
                           F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)
        arms['reports_pulse']=sum(bool(r['candidate'].get('pulse')) for r in group)
        arms['eligible']=sum(r['candidate']['eligible'] for r in group)
        summary[cond]=arms
    vertical=summary['vertical'];replacement=summary['replacement']
    proceed=(replacement['candidate']['F1']>replacement['base']['F1'] and
             (vertical['candidate']['positive']-vertical['base']['positive'])/108<=.02)
    decision=dict(evidence=sha(path),summary=summary,proceed=proceed)
    (OUT/'gate-decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    print(json.dumps(decision))
if __name__=='__main__':main()
