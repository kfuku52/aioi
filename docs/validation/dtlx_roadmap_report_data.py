"""All-input summaries, preserving frozen inference/analysis sources."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.stats import beta

ROOT=Path(__file__).resolve().parents[2]
base=ROOT/'benchmarks/results/msc-mechanism-study'
rows=json.loads((base/'results.json').read_text())
sequence=json.loads((ROOT/'benchmarks/results/msc-sequence-ablation/results.json').read_text())
diagnostics=json.loads((base/'diagnostics.json').read_text())
rng=np.random.default_rng(20261119)
report={}
for sites in [100,500]:
    group=[r for r in rows+sequence if r['sites']==sites]
    mean={m:dict(inputs=len([r for r in group if r['method']==m]),
                mean_RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in group if r['method']==m])))
          for m in ['DTL','DTLX','GeneRax_DTL','sequence_only']}
    by_start={start:{m:float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in group if r['method']==m and r['start']==start]))
              for m in mean} for start in ['NJ','random']}
    pair={}
    for method,comparator in [('DTLX','DTL'),('DTL','sequence_only'),('DTLX','sequence_only'),('GeneRax_DTL','DTL')]:
        a={(r['family'],r['start']):r for r in group if r['method']==method}
        b={(r['family'],r['start']):r for r in group if r['method']==comparator}
        families=sorted({f for f,s in a});values=np.array([np.mean([a[f,s]['metrics']['unrooted_rf_normalized']-b[f,s]['metrics']['unrooted_rf_normalized'] for s in ['NJ','random']]) for f in families])
        samples=values[rng.integers(0,len(values),size=(10000,len(values)))].mean(axis=1)
        pair[method+'-'+comparator]=dict(independent_families=len(families),delta=float(values.mean()),CI95=[float(v) for v in np.quantile(samples,[.025,.975])])
    report[str(sites)]=dict(all_starts=mean,by_start=by_start,paired_family_bootstrap=pair,
        known_MSC_diagnostics={m:dict(inputs=48,mean_RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in diagnostics if r['sites']==sites and r['method']==m])))
             for m in ['MSC_max_root','MSC_sum_roots']})
calibration=json.loads((ROOT/'benchmarks/results/dtlx-process-calibration/analysis.json').read_text())
for sites,entry in calibration['summary'].items():
    for eta,cell in entry.items():
        k=cell['supported_X'];n=cell['independent_H']
        cell['support_fraction']=k/n
        cell['binomial_descriptive_CI95']=[float(beta.ppf(.025,k,n-k+1)) if k else 0.,
                                          float(beta.ppf(.975,k+1,n-k)) if k<n else 1.]
        cell['CI_limitation']='Conditional shared calibration thresholds can correlate decisions; interval does not integrate calibration uncertainty.'
        actual=[r for r in calibration['validation_support'] if str(r['sites'])==sites and str(r['eta_true'])==eta]
        if float(eta)>0:
            realized=[r for r in actual if r['realized_X_blocks']>0]
            cell['support_among_realized_X_posthoc']=dict(families=len(realized),supported=sum(r['X_supported'] for r in realized))
output=dict(all_primary_runs=576,sequence_ablation_runs=192,sequence_ablation_posthoc=True,
    all_primary_inputs_retained=True,no_known_MSC_speed_or_GeneRax_superiority_claim=True,
    mechanism_study=report,process_calibration=calibration['summary'])
(ROOT/'benchmarks/results/dtlx-roadmap-verification/report-data.json').write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps(output,indent=2))
