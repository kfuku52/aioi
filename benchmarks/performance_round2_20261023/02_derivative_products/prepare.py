#!/usr/bin/env python3
"""Create isolated complete source and equally compiled extracted kernel bodies."""
from pathlib import Path
import difflib, json, hashlib
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'benchmarks/results/performance-round2-20261023/02_derivative_products'
BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source/src/sequence/likelihood.cpp'
a=BASE.read_text()
start=a.index('std::array<double,3> EdgeLikelihood::derivatives(double length) const {')
end=a.index('\ndouble SequenceLikelihood::evaluate(',start)
body=a[start:end]
old='const auto& s=substitution;const auto n=s.states;const auto cats=s.rates.size();std::vector<double> decay(cats*n);\n    for(std::size_t cat=0;cat<cats;++cat) for(unsigned k=0;k<n;++k) decay[cat*n+k]=std::exp(s.eigenvalues[k]*length*s.rates[cat]);'
new='const auto& s=substitution;const auto n=s.states;const auto cats=s.rates.size();const auto span=cats*n;std::vector<double> decay(2*span);\n    // Products are per-call because the public substitution may be mutated.\n    for(std::size_t cat=0;cat<cats;++cat) for(unsigned k=0;k<n;++k) {decay[cat*n+k]=std::exp(s.eigenvalues[k]*length*s.rates[cat]);decay[span+cat*n+k]=s.eigenvalues[k]*s.rates[cat];}'
assert body.count(old)==1
candidate_body=body.replace(old,new).replace('lambda=s.eigenvalues[k]*s.rates[cat];p+=v','lambda=decay[span+cat*n+k];p+=v')
b=a[:start]+candidate_body+a[end:]
(OUT/'source/likelihood.cpp').write_text(b)
patch=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp'))
(ROOT/'benchmarks/performance_round2_20261023/02_derivative_products/production.patch').write_text(patch)
headers='#include "aioi/likelihood.hpp"\n#include "aioi/timing.hpp"\n#include "aioi/error.hpp"\n#include <algorithm>\n#include <cmath>\n#include <limits>\nnamespace aioi {\n'
alias='\n const auto& substitution=edge.substitution; const auto& coefficients=edge.coefficients; const auto& inside=edge.inside; const auto& outside=edge.outside; const auto& pattern_weights=edge.pattern_weights; const auto& log_scales=edge.log_scales; const auto& mixture_centers=edge.mixture_centers; const auto& category_scales=edge.category_scales;\n'
for name,text in [('baseline',body),('candidate',candidate_body)]:
 text=text.replace('std::array<double,3> EdgeLikelihood::derivatives(double length) const {','std::array<double,3> '+name+'_derivatives(const EdgeLikelihood& edge,double length) {'+alias)
 text=text.replace('return {evaluate(length),NAN,NAN}','return {edge.evaluate(length),NAN,NAN}')
 (OUT/f'source/{name}.cpp').write_text(headers+text+'\n}\n')
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [BASE,OUT/'source/likelihood.cpp',OUT/'source/baseline.cpp',OUT/'source/candidate.cpp']}
(OUT/'source-hashes.json').write_text(json.dumps(manifest,indent=2)+'\n')
