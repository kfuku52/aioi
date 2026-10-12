"""Numerical tie sensitivity, explicitly posthoc; original analysis is retained."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'benchmarks/results/dtlx-process-calibration'
old=json.loads((BASE/'analysis.json').read_text())
rows=old['calibration_and_validation_statistics'];result={}
# Same 1e-6 objective-equivalence tolerance used by the earlier frozen comparisons.
tolerance=1e-6
for n in [100,500]:
    counts={}
    for eta in [0,.5]:
        supported=0;total=0
        for row in rows:
            if row['split']!='validation' or row['sites']!=n or row['eta_true']!=eta:continue
            calibration=[r['statistic'] for r in rows if r['split']=='calibration' and r['sites']==n and r['stratum']==row['stratum']]
            p=(1+sum(value>=row['statistic']-tolerance for value in calibration))/21
            supported+=p<=.05;total+=1
        counts[str(eta)]=dict(families=total,supported_X=supported)
    result[str(n)]=counts
record=dict(posthoc_sensitivity=True,not_prespecified_replacement=True,tie_tolerance=tolerance,
            original_support_rule_unchanged=True,results=result)
(BASE/'tie-sensitivity.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
