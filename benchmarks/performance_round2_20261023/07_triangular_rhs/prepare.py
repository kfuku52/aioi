#!/usr/bin/env python3
"""Prepare the P07-only overlay from the frozen source; no build or execution."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/07_triangular_rhs'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source/src/reconciliation/undated.cpp'
source = BASE.read_text()
old = '''        ++statistics.triangular;timing_count(TimingCounter::dtl_triangular_solves);auto result=source;'''
new = '''        ++statistics.triangular;timing_count(TimingCounter::dtl_triangular_solves);
        // Keep an independent original RHS for the unchanged residual check.
        // The returned vector keeps its own storage; subsequent solves overwrite
        // only backend scratch, already included in working_memory_bytes().
        auto& original=solve_next;original=source;auto result=std::move(source);'''
assert source.count(old) == 1
candidate = source.replace(old, new, 1)
old_residual = 'solve_residual=std::max(solve_residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));'
new_residual = 'solve_residual=std::max(solve_residual,std::abs(value-original[i]));norm=std::max(norm,std::abs(original[i]));'
assert candidate.count(old_residual) == 1
candidate = candidate.replace(old_residual, new_residual, 1)
path = OUT / 'candidate-source/src/reconciliation/undated.cpp'
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(candidate)
(OUT / 'build').mkdir(exist_ok=True)
(OWN / 'production.patch').write_text(''.join(difflib.unified_diff(source.splitlines(True), candidate.splitlines(True), fromfile='a/src/reconciliation/undated.cpp', tofile='b/src/reconciliation/undated.cpp')))
(OUT / 'preparation.json').write_text(json.dumps(dict(status='prepared_unbuilt_unmeasured',baseline_source=str(BASE.relative_to(ROOT)),baseline_sha256=hashlib.sha256(source.encode()).hexdigest(),candidate_source=str(path.relative_to(ROOT)),candidate_sha256=hashlib.sha256(candidate.encode()).hexdigest()),indent=2)+'\n')
