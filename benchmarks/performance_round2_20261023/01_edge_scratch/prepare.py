#!/usr/bin/env python3
from pathlib import Path
import difflib, hashlib, json
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/01_edge_scratch'
original=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source/src/sequence/likelihood.cpp'
s=original.read_text()
helper='''// Most branch trials use at most 20 states and five rate categories.
// Keep their temporary storage local without limiting mutable public models.
template<class T,std::size_t Local> class EdgeScratch {
    std::array<T,Local> local_;
    std::vector<T> overflow_;
    T* values_;
public:
    explicit EdgeScratch(std::size_t count) : values_(local_.data()) {
        if(count>Local) {overflow_.resize(count);values_=overflow_.data();}
    }
    T& operator[](std::size_t i) {return values_[i];}
};
'''
c=s.replace('namespace {\nvoid checked','namespace {\n'+helper+'void checked',1)
c=c.replace('std::vector<double> decay(categories*n);','EdgeScratch<double,160> decay(categories*n);')
c=c.replace('std::vector<std::vector<double>> fallback(categories);','EdgeScratch<std::vector<double>,8> fallback(categories);')
c=c.replace('std::vector<double> probabilities(categories);','EdgeScratch<double,8> probabilities(categories);')
c=c.replace('std::vector<double> decay(cats*n);','EdgeScratch<double,160> decay(cats*n);')
c=c.replace('std::vector<std::vector<double>> matrix(cats),first(cats),second(cats);','EdgeScratch<std::vector<double>,8> matrix(cats),first(cats),second(cats);')
(OUT/'candidate-source/src/sequence').mkdir(parents=True,exist_ok=True)
(OUT/'candidate-source/src/sequence/likelihood.cpp').write_text(c)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),c.splitlines(True),fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp')))
a=s.index('double EdgeLikelihood::evaluate(double length) const {')
b=s.index('double SequenceLikelihood::evaluate(const Tree& tree)',a)
ref=s[a:b]
fields='substitution pattern_weights coefficients log_scales inside outside mixture_centers category_scales'.split()
prefix=''.join('const auto& '+f+'=edge.'+f+';' for f in fields)+'\n'
ref=ref.replace('double EdgeLikelihood::evaluate(double length) const {','double frozen_evaluate(const EdgeLikelihood& edge,double length) {\n'+prefix)
ref=ref.replace('std::array<double,3> EdgeLikelihood::derivatives(double length) const {','std::array<double,3> frozen_derivatives(const EdgeLikelihood& edge,double length) {\n'+prefix)
ref=ref.replace('{evaluate(length),NAN,NAN}','{frozen_evaluate(edge,length),NAN,NAN}')
ref='''// Generated verbatim arithmetic from the frozen round2 baseline.
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
namespace aioi { namespace {
double logadd(double a,double b) {
 if(a==-std::numeric_limits<double>::infinity()) return b;
 if(b==-std::numeric_limits<double>::infinity()) return a;
 const double m=std::max(a,b); return m+std::log(std::exp(a-m)+std::exp(b-m));
}
}
'''+ref+'\n}\n'
(HERE/'frozen_reference.cpp').write_text(ref)
(OUT/'preparation.json').write_text(json.dumps({'frozen_source_sha256':hashlib.sha256(s.encode()).hexdigest(),'candidate_source_sha256':hashlib.sha256(c.encode()).hexdigest(),'protocol_sha256':hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest()},indent=2)+'\n')
print('prepared exact frozen functions and candidate patch')
