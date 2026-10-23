#!/usr/bin/env python3
"""Prepare only the isolated proposal source; never edit the working source."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'benchmarks/results/performance-round2-20261023/04_transition_storage'
BASE = ROOT / 'benchmarks/results/performance-round2-20261023/baseline-source/src/sequence/likelihood.cpp'
before = BASE.read_text()
original_before = before
# Both measurement variants receive the same transaction correction. The
# standalone allocation sweep exposed this defect in the frozen baseline too.
evaluation = before.index('double SequenceLikelihood::evaluate(const Tree& tree) {')
loop = before.index('    for(auto id:order) {', evaluation)
end = before.index('\nstd::string beagle_resources_json()', loop)
section = before[loop:end]
assert section.endswith('    return result;\n}')
section = '    try {\n' + section[:-1] + '    } catch(...) {\n        // Keys only certify partials after every update succeeds.\n        impl_->beagle_keys.clear();\n        throw;\n    }\n}'
before = before[:loop] + section + before[end:]
(OUT / 'source/baseline-likelihood.cpp').write_text(before)
safety_patch = ''.join(difflib.unified_diff(original_before.splitlines(True), before.splitlines(True), fromfile='a/src/sequence/likelihood.cpp', tofile='b/src/sequence/likelihood.cpp'))
(Path(__file__).resolve().parent / 'allocation-recovery.patch').write_text(safety_patch)
start = before.index('std::vector<double> Substitution::transition(double length) const {')
end = before.index('\nPatterns compress_patterns(', start)
original = before[start:end]
body = original[original.index('\n')+1:original.rindex('\n}')]
body = body.replace('    std::vector<double> result(states*states,0);\n', '')
body = body.replace('if(length==0) {for(std::size_t i=0;i<states;++i) result[i*states+i]=1;return result;}', 'if(length==0) {std::fill(result.begin(),result.end(),0);for(std::size_t i=0;i<states;++i) result[i*states+i]=1;return;}')
body = body.replace('    return result;', '')
# Keep every numerical expression, loop order and check from the frozen source.
helper = 'namespace {\nvoid fill_transition(const Substitution& s,double length,std::span<double> result) {\n    const auto states=s.states;const auto& eigenvalues=s.eigenvalues;const auto& eigenvectors=s.eigenvectors;const auto& frequencies=s.frequencies;\n' + body + '\n}\n}\n'
wrapper = '''std::vector<double> Substitution::transition(double length) const {
    if(!(length>=0&&std::isfinite(length))) invalid("Substitution branch length must be nonnegative and finite");
    std::vector<double> result(states*states,0);
    fill_transition(*this,length,result);
    return result;
}'''
after = before[:start] + helper + wrapper + before[end:]
old = 'for(double rate:substitution.rates) {const auto m=substitution.transition(node.length.value_or(.1)*rate);std::copy(m.begin(),m.end(),native_matrices[id].begin()+static_cast<std::ptrdiff_t>(offset));offset+=m.size();}'
new = 'for(double rate:substitution.rates) {const auto width=substitution.states*substitution.states;fill_transition(substitution,node.length.value_or(.1)*rate,native_matrices[id].subspan(offset,width));offset+=width;}'
assert after.count(old) == 1
after = after.replace(old, new)
old = '''auto& matrices=impl_->transition_buffer;matrices.clear();
            for(double rate:s.rates) {auto matrix=s.transition(node.length.value_or(.1)*rate);matrices.insert(matrices.end(),matrix.begin(),matrix.end());}'''
new = '''auto& matrices=impl_->transition_buffer;const auto width=s.states*s.states;matrices.resize(s.rates.size()*width);std::size_t offset=0;
            for(double rate:s.rates) {fill_transition(s,node.length.value_or(.1)*rate,std::span<double>(matrices).subspan(offset,width));offset+=width;}'''
assert after.count(old) == 1
after = after.replace(old, new)
(OUT / 'source/likelihood.cpp').write_text(after)
patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/src/sequence/likelihood.cpp', tofile='b/src/sequence/likelihood.cpp'))
(Path(__file__).resolve().parent / 'candidate.patch').write_text(patch)
(OUT / 'source-hashes.json').write_text(json.dumps({'original_baseline_source_sha256':hashlib.sha256(original_before.encode()).hexdigest(),'guarded_baseline_source_sha256':hashlib.sha256(before.encode()).hexdigest(),'candidate_source_sha256':hashlib.sha256(after.encode()).hexdigest()},indent=2)+'\n')
