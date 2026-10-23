#!/usr/bin/env python3
"""Audit frozen inputs, minimal patch, complete timings and fixed gates."""
import argparse, difflib, hashlib, json, os
from pathlib import Path
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','use run_serial.py'
p=argparse.ArgumentParser();p.add_argument('--series',default='first');args=p.parse_args()
root=Path(__file__).resolve().parents[3];base=root/'benchmarks/results/performance-round2-20261023';out=base/'02_derivative_products';own=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((base/'source-manifest.json').read_text());frozen=base/'baseline-source/src/sequence/likelihood.cpp'
assert sha(frozen)==manifest['src/sequence/likelihood.cpp']
a=frozen.read_text();b=(out/'source/likelihood.cpp').read_text()
patch=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp'))
assert patch==(own/'production.patch').read_text()
original_body=a[a.index('std::array<double,3> EdgeLikelihood::derivatives'):a.index('\ndouble SequenceLikelihood::evaluate(')]
candidate_body=b[b.index('std::array<double,3> EdgeLikelihood::derivatives'):b.index('\ndouble SequenceLikelihood::evaluate(')]
assert a.replace(original_body,candidate_body)==b
hashes=json.loads((out/(args.series+'-hashes.json')).read_text())
assert all(sha(root/name)==value for name,value in hashes.items()),'measured source or binary inventory changed'
raw=json.loads((out/(args.series+'-raw.json')).read_text());summary=json.loads((out/(args.series+'-summary.json')).read_text())
assert len(raw)==96
assert summary['failures']==sum(r['status']!='success' for r in raw)
assert all(c['successful_pairs']==7 and c['equivalent'] for c in summary['cells'])
ratios={c['cell']:c['median_paired_kernel_ratio'] for c in summary['cells']}
verified=all(v['status']=='passed' for v in summary['verification'].values())
allocations_unchanged=all(v['baseline_allocations']==v['candidate_allocations'] for v in summary['verification'].values())
no_regression=all(r<=1.03 for r in ratios.values());benefit=any(r<=.95 for r in ratios.values())
result=dict(status='pass',series=args.series,source_manifest_verified=True,production_patch_only_derivatives=True,measured_inventory_verified=True,processes=len(raw),measured_pairs=42,failures=summary['failures'],verification_passed=verified,allocations_unchanged=allocations_unchanged,median_paired_ratios=ratios,no_representative_regression_over_3_percent=no_regression,any_reproducible_benefit_requires_second_series=benefit,first_pass_gate=verified and summary['failures']==0 and no_regression and benefit,decision='candidate pending second series and CLI' if verified and summary['failures']==0 and no_regression and benefit else 'reject under registered first-pass gate')
(out/(args.series+'-audit.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
