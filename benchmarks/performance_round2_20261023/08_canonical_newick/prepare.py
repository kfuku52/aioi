#!/usr/bin/env python3
"""Produce a minimal full-translation-unit overlay, plus the exact old oracle."""
from pathlib import Path
import difflib
import hashlib
import json
import os

assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use run_serial.py.'
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT/'benchmarks/results/performance-round2-20261023/08_canonical_newick'
SOURCE = ROOT/'benchmarks/results/performance-round2-20261023/baseline-source/src/sequence/likelihood.cpp'
source = SOURCE.read_text()
start = source.index('std::string canonical_newick(')
end = source.index('\nSubstitution make_substitution(', start)
old = source[start:end]
new = old.replace('std::function<std::string(NodeId)> visit=[&](NodeId id) {',
                  'auto visit=[&](auto&& self,NodeId id)->std::string {')
needle = '''        } else {
            std::vector<std::string> children; for(auto c:node.children) children.push_back(visit(c));'''
replacement = '''        } else if(node.children.size()==2) {
            auto left=self(self,node.children[0]),right=self(self,node.children[1]);
            if(right<left) std::swap(left,right);
            result="(";result+=left;result+=",";result+=right;result+=")";
        } else {
            std::vector<std::string> children; for(auto c:node.children) children.push_back(self(self,c));'''
assert old.count(needle) == 1
new = new.replace(needle, replacement).replace('return visit(tree.root)+";";', 'return visit(visit,tree.root)+";";')
assert new != old and 'std::function' not in new and 'visit(c)' not in new
target = OUT/'source/src/sequence/likelihood.cpp'
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(source[:start]+new+source[end:])
oracle = OUT/'frozen_reference.cpp'
oracle.write_text('#include "aioi/tree.hpp"\n#include <functional>\n#include <algorithm>\n#include <sstream>\n#include <iomanip>\nnamespace aioi {\n'+old.replace('canonical_newick(', 'frozen_canonical_newick(', 1)+'\n}\n')
patch = ''.join(difflib.unified_diff(source.splitlines(True),target.read_text().splitlines(True),
                                   fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp'))
(HERE/'candidate.patch').write_text(patch)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
paths = [SOURCE,target,oracle,HERE/'prepare.py',ROOT/'docs/performance_round2_20261023/08_canonical_newick/protocol.md']
(OUT/'preparation.json').write_text(json.dumps({'source_hashes': {str(p.relative_to(ROOT)):sha(p) for p in paths},
 'changes':'Only canonical_newick: generic recursion and ordered binary children; arbitrary arities unchanged.'},indent=2)+'\n')
print('Prepared canonical Newick full translation unit and exact frozen oracle.')
