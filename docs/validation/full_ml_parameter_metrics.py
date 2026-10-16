"""Post-measurement native rate accuracy; reporting code, outside inference keys.

No rate truth for MSC or the synthetic modulo7 scale fixture. GeneRax rate units
are not compared. Conditions/prefixes first average within each known-rate family.
The simulator uses the same undated dimensionless propensities; admission is
metadata-conditioned and each estimate uses one family, so this is not a claim
of consistent recovery of generating rates from a short alignment.
"""
import collections, json, math, statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'benchmarks/results/full-ml-heldout'
def read(p):return json.loads(p.read_text())

rows=read(BASE/'paired-results.json');families={}
for d in read(BASE/'five-datasets.json'):
    meta=read(Path(d['directory'])/'history.json')
    families[d['family']]=meta.get('generating_rates')
result={}
for method in ['baseline','fast']:
    values=collections.defaultdict(lambda:collections.defaultdict(list));inputs=set()
    for row in rows:
        if row['method']!=method or not row['returned_verified']:continue
        truth=families[row['family']]
        if truth is None:continue
        assert len(truth)==3
        v=read(Path(row['folder'])/'aioi.run.json')
        assert v['model']['dtl_parameters']['semantics']=='undated_dimensionless_propensities'
        for name,t in zip(['duplication','transfer','loss'],truth):
            estimate=v['model']['dtl_parameters'][name];assert math.isfinite(estimate)
            values[name][row['family']].append(abs(estimate-t))
        inputs.add(row['dataset'])
    result[method]=dict(inputs=len(inputs),families=len(next(iter(values.values()))),
        MAE={name:statistics.mean(statistics.mean(v) for v in grouped.values()) for name,grouped in values.items()},
        family_MAE={name:{family:statistics.mean(v) for family,v in grouped.items()} for name,grouped in values.items()})
assert result['baseline']==result['fast']
(ROOT/'docs/validation/full-ml-parameter-accuracy.json').write_text(json.dumps(dict(policy=__doc__,results=result),indent=2)+'\n')
print({m:{k:v for k,v in data.items() if k!='family_MAE'} for m,data in result.items()})
