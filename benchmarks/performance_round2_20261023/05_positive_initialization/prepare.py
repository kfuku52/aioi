#!/usr/bin/env python3
"""Prepare a minimal isolated candidate and mechanically renamed frozen oracle."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'benchmarks/results/performance-round2-20261023'
HERE = Path(__file__).resolve().parent
OUT = BASE / '05_positive_initialization'
FROZEN = BASE / 'baseline-source'
REL = Path('src/reconciliation/positive_recipients.cpp')
original = (FROZEN / REL).read_text()
old = 'subtree_.assign(values.begin(),values.end());incomparable_.assign(size_,0);'
new = 'subtree_.assign(values.begin(),values.end());incomparable_.resize(size_);incomparable_[root_]=0;'
assert original.count(old) == 1
candidate = original.replace(old,new)
old = 'output.assign(size_,0);\n    for(std::size_t i=0;i<size_;++i) if(counts_[i]) output[i]=static_cast<double>(incomparable_[i]/static_cast<long double>(counts_[i]));'
new = 'output.resize(size_);\n    for(std::size_t i=0;i<size_;++i) output[i]=counts_[i]?static_cast<double>(incomparable_[i]/static_cast<long double>(counts_[i])):0;'
assert candidate.count(old) == 1
candidate = candidate.replace(old,new)
(OUT / 'source' / REL).parent.mkdir(parents=True,exist_ok=True)
(OUT / 'source' / REL).write_text(candidate)
(OUT / 'frozen_baseline.hpp').write_text((FROZEN/'include/aioi/detail/positive_recipients.hpp').read_text().replace('PositiveRecipients','BaselinePositiveRecipients'))
(OUT / 'frozen_baseline.cpp').write_text(original.replace('"aioi/detail/positive_recipients.hpp"','"frozen_baseline.hpp"').replace('PositiveRecipients','BaselinePositiveRecipients'))
(HERE / 'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='a/'+str(REL),tofile='b/'+str(REL))))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
files=[FROZEN/REL,OUT/'source'/REL,OUT/'frozen_baseline.hpp',OUT/'frozen_baseline.cpp',HERE/'candidate.patch',ROOT/'docs/performance_round2_20261023/05_positive_initialization/registration.md']
(OUT/'preparation.json').write_text(json.dumps({'files':{str(p.relative_to(ROOT)):sha(p) for p in files}},indent=2)+'\n')
print('Prepared isolated production candidate and mechanically renamed frozen oracle.')
