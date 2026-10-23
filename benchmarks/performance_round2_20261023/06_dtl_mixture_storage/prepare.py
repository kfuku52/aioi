#!/usr/bin/env python3
"""Make the isolated P06 overlay without touching production or frozen source."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source/src/reconciliation/undated.cpp'
source = BASE.read_text()
candidate = source.replace('#include <numeric>\n', '#include <numeric>\n#include <span>\n', 1)
candidate = candidate.replace('Inside add_term_views(const std::vector<std::pair<double,const Inside*>>& terms) {',
                              'Inside add_term_views(std::span<const std::pair<double,const Inside*>> terms) {', 1)
old = '''            std::vector<Impl::Value> owners;owners.reserve(5);
            std::vector<std::pair<double,const Inside*>> terms;terms.reserve(5);
            auto term=[&](double weight,Impl::Value value) {terms.emplace_back(weight,&value->inside);owners.push_back(std::move(value));};'''
new = '''            // A binary node has the base term and at most two terms per
            // internal child. Retain all five owners across cache eviction.
            std::array<Impl::Value,5> owners;
            std::array<std::pair<double,const Inside*>,5> terms;
            std::size_t term_count=0;
            auto term=[&](double weight,Impl::Value value) {
                terms[term_count]={weight,&value->inside};owners[term_count++]=std::move(value);
            };'''
assert source.count(old) == 1
candidate = candidate.replace(old, new, 1)
old_call = 'Impl::CachedInside{add_term_views(terms),impl_->next_token++}'
new_call = 'Impl::CachedInside{add_term_views(std::span(terms).first(term_count)),impl_->next_token++}'
assert candidate.count(old_call) == 1
candidate = candidate.replace(old_call, new_call, 1)
path = OUT / 'candidate-source/src/reconciliation/undated.cpp'
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(candidate)
(OUT / 'build').mkdir(exist_ok=True)
(OWN / 'production.patch').write_text(''.join(difflib.unified_diff(source.splitlines(True), candidate.splitlines(True),
    fromfile='a/src/reconciliation/undated.cpp', tofile='b/src/reconciliation/undated.cpp')))
(OUT / 'preparation.json').write_text(json.dumps({'status':'prepared_unbuilt_unmeasured',
    'baseline_source': str(BASE.relative_to(ROOT)), 'baseline_sha256':hashlib.sha256(source.encode()).hexdigest(),
    'candidate_source':str(path.relative_to(ROOT)), 'candidate_sha256':hashlib.sha256(candidate.encode()).hexdigest()}, indent=2)+'\n')
