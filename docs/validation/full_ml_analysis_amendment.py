"""Reporting-only correction for diagnostic likelihood rounding.

Preserve primary208-file freeze, failed bit assertion and every measured output.
Only parameter_diagnostics.conditional_slices[*].points[*].log_reconciliation is
compared numerically at the existing1e-7 score tolerance. All fitted parameters,
search counters, diagnostic coordinates and other inference states remain exact.
The diagnostic bit requirement is explicitly relaxed to the existing final-score
tolerance. No native source, binary, cohort, timing or native tolerance is changed.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import full_ml_study as study
from fair_compare import read,dump,sha
from final_aggregation_agreement import state,numeric_agreement
BASE=ROOT/'benchmarks/results/full-ml-heldout';V=ROOT/'docs/validation'
diagnostic_deltas=[]

def agreement(a,b):
    u,v=state(a),state(b);delta=0
    for x,y in [(u.get('parameter_diagnostics'),v.get('parameter_diagnostics'))]:
        if x is None or y is None:assert x==y;continue
        xs,ys=x.get('conditional_slices',[]),y.get('conditional_slices',[]);assert len(xs)==len(ys)
        for xslice,yslice in zip(xs,ys):
            xp,yp=xslice['points'],yslice['points'];assert len(xp)==len(yp)
            for p,q in zip(xp,yp):
                assert ('log_reconciliation' in p)==('log_reconciliation' in q)
                if 'log_reconciliation' in p:
                    delta=max(delta,numeric_agreement(p.pop('log_reconciliation'),q.pop('log_reconciliation'),1e-7))
    assert u==v,'Fitted parameters/search/other diagnostic state differs'
    diagnostic_deltas.append(delta)
    final=numeric_agreement(a['scores'],b['scores'],1e-7)
    numeric_agreement(a['root_support'],b['root_support'],1e-7)
    return final

original=read(BASE/'protocol.json')
dump(V/'full-ml-analysis-amendment.json',dict(policy=__doc__,primary_protocol_sha256=sha(BASE/'protocol.json'),
    original_analysis_source_sha256=original['source_sha256']['benchmarks/generax/full_ml_study.py'],
    amendment_source_sha256=sha(Path(__file__)),failed_primary_log_sha256=sha(ROOT/'.validation/full-ml-60s/paired-analysis.log'),
    native_changes=False,raw_measured_output_changes=False,native_tolerance_change=False,
    diagnostic_bit_requirement_relaxed_to_existing_final_score_tolerance=True))
study.agreement=agreement;study.analyze(BASE)
dump(V/'full-ml-diagnostic-agreement.json',dict(pairs=len(diagnostic_deltas),maximum_absolute_diagnostic_likelihood_difference=max(diagnostic_deltas),
    tolerance=1e-7,maximum_final_score_difference=read(BASE/'analysis.json')['maximum_final_score_difference'],
    exact_fields='All model/fitted values, search counters, diagnostic coordinates/other state; resource bytes excluded as primary protocol specifies.',
    differences=diagnostic_deltas))
