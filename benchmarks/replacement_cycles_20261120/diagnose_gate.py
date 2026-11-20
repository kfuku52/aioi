"""Post-decision explanation, without refitting or changing the threshold."""
from collections import Counter
import gzip
import json
from statistics import median
from inputs_study import OUT
from trees import parse,summary

def main():
    def read(name):
        return list(map(json.loads,gzip.open(OUT/(name+'.jsonl.gz'),'rt')))
    inputs={r['family']:r for r in read('gate')}
    book={}
    for cond in ['replacement','vertical','additive']:
        rows=[r for r in read('gate-results') if r['condition']==cond]
        cherry=Counter();extra=Counter()
        for r in rows:
            c=inputs[r['family']]
            calls=r['candidate'].get('pulse',[])
            for z in calls:
                extra[('correct' if z in r['truth_T2'] else 'wrong')+('_already' if z in r['base'] else '_new')]+=1
            for z in r['truth_T2']:
                a,b,_,_=json.loads(z)
                is_cherry=frozenset(a+b) in summary(parse(c['truth_root']))[1]
                group='sister' if is_cherry else 'not_sister'
                cherry[group+'_truth']+=1
                cherry[group+'_in_baseline']+=z in r['base']
                cherry[group+'_in_pulse']+=z in calls
        costs={}
        for stage in ['baseline_cost','additional_cost']:
            costs[stage]={k:median(r[stage][k] for r in rows)/(2**20 if k=='rss' else 1) for k in ['wall','cpu','rss']}
        book[cond]=dict(pulse_calls=extra,cherries=cherry,costs=costs)
    (OUT/'gate-diagnosis.json').write_text(json.dumps(book,indent=2)+'\n')
if __name__=='__main__':main()
