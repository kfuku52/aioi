#!/usr/bin/env python3
from collections import Counter
from pathlib import Path
import hashlib,json,os
R=Path(__file__).resolve().parents[3]/'benchmarks/results/performance-round2-20261023/10_dense_scalar'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
results={}
for attempt,mode in [('attempt01_bit_mismatch','audit'),('attempt02_residual_boundary_mismatch','boundary')]:
    d=R/attempt;a=(d/(mode+'_baseline.stdout')).read_text().splitlines();b=(d/(mode+'_candidate.stdout')).read_text().splitlines()
    assert len(a)==len(b)
    differences=[];directions=Counter();by_dimension=Counter();by_record_type=Counter()
    for before,after in zip(a,b):
        if before!=after:
            if ' ERROR ' in before and ' OK' in after:label='baseline_reject_candidate_accept'
            elif ' OK' in before and ' ERROR ' in after:label='baseline_accept_candidate_reject'
            elif ' OK' in before and ' OK' in after:label='returned_double_bits_differ'
            else:label='other'
            directions[label]+=1;parts=before.split();by_dimension[parts[2] if mode=='boundary' or parts[0]=='witness' else parts[3]]+=1;by_record_type[parts[0]]+=1
            differences.append(dict(baseline=before,candidate=after,kind=label))
    x=dict(records=len(a),different_records=len(differences),difference_kinds=dict(directions),differences_by_record_type=dict(by_record_type),differences_by_n=dict(by_dimension),first_differences=differences[:3],baseline_transcript_sha256=hashlib.sha256((d/(mode+'_baseline.stdout')).read_bytes()).hexdigest(),candidate_transcript_sha256=hashlib.sha256((d/(mode+'_candidate.stdout')).read_bytes()).hexdigest())
    if attempt.startswith('attempt02'):
        x['general_native_exact']= (d/'audit_baseline.stdout').read_bytes()==(d/'audit_candidate.stdout').read_bytes()
        x['general_probe_exact']= (d/'audit_baseline_probe.stdout').read_bytes()==(d/'audit_candidate_probe.stdout').read_bytes()
        x['general_totals']=(d/'audit_baseline.stdout').read_text().splitlines()[-1]
        x['long_double_mantissa_bits']=(d/'audit_baseline.stdout').read_text().splitlines()[0]
        x['substitute_source_unchanged']=(d/'baseline_dense_lu.cpp').read_text().split('std::vector<double> DenseLu::solve(')[0]==(d/'candidate_dense_lu.cpp').read_text().split('std::vector<double> DenseLu::solve(')[0]
    results[attempt]=x
(R/'failure_summary.json').write_text(json.dumps(results,indent=2)+'\n')
for k,v in results.items():print(k,v['records'],v['different_records'],v['difference_kinds'],flush=True)
