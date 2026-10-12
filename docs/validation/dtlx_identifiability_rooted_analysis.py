"""Separate true-root control, preserving the frozen original profile analysis."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'benchmarks/generax'))
from trees import parse, summary

BASE = ROOT / 'benchmarks/results/dtlx-identifiability'
rooted = lambda text: tuple(sorted(tuple(sorted(c)) for c in summary(parse(text))[1]))
rows = []
for d in json.loads((BASE / 'datasets.json').read_text()):
    folder = Path(d['candidates']).parent
    all_profiles = [json.loads(line) for line in (folder / 'profiles.jsonl').read_text().splitlines()]
    truth = next(v for v in all_profiles if v['id'] == 'truth')
    exact = [v for v in truth['roots'] if rooted(v['tree']) == rooted(Path(d['truth']).read_text())]
    assert len(exact) == 1
    profiles = exact[0]['profiles']
    rows.append(dict(id=d['id'], family=d['family'], suite=d['suite'], eta_true=d['eta_true'],
        true_root_tree=exact[0]['tree'], profiles=profiles,
        T_gain=profiles['DTL']['log_reconciliation'] - profiles['DL']['log_reconciliation'],
        X_gain=profiles['DTLX']['log_reconciliation'] - profiles['DTL']['log_reconciliation'],
        T_gain_given_X=profiles['DTLX']['log_reconciliation'] - profiles['DLX']['log_reconciliation']))
aggregate = {}
for suite, eta in [('MSC', None), ('MLMSC-II', None), ('X1', 0), ('X1', .5)]:
    group = [r for r in rows if r['suite'] == suite and r['eta_true'] == eta]
    aggregate[f'{suite}:eta{eta}'] = dict(families=len(group),
        DTL_positive_T=sum(r['profiles']['DTL']['T'] >= 1e-5 for r in group),
        X_positive_T=sum(r['profiles']['DTLX']['T'] >= 1e-5 for r in group),
        X_positive_eta=sum(r['profiles']['DTLX']['eta'] >= 1e-5 for r in group),
        T_gain_over_DL=sum(r['T_gain'] > 1e-4 for r in group),
        X_gain_over_DTL=sum(r['X_gain'] > 1e-4 for r in group),
        T_gain_given_X=sum(r['T_gain_given_X'] > 1e-4 for r in group))
record = dict(posthoc=True, true_root_and_U_fixed=True, not_event_detection=True,
              continuous_global_optimum_certified=False, aggregate=aggregate, scenarios=rows)
(BASE / 'rooted-analysis.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(aggregate, indent=2))
