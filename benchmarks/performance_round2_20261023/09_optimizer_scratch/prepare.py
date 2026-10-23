#!/usr/bin/env python3
"""Freeze whole-source candidate and namespace-isolated baseline; no production edits."""
from pathlib import Path
import difflib,hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch'
BASE=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source/src/search/optimize.cpp'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
a=BASE.read_text()
old='''        g.resize(n);
        for(std::size_t i=0;i<n;++i) {
            const double step=1e-4*(1+std::abs(point[i]));auto a=point,b=point;'''
new='''        g.resize(n);
        auto a=point,b=point;
        for(std::size_t i=0;i<n;++i) {
            const double step=1e-4*(1+std::abs(point[i]));'''
assert a.count(old)==1
b=a.replace(old,new,1)
old='''            g[i]=(fb-fa)/(b[i]-a[i]);
        }'''
new='''            g[i]=(fb-fa)/(b[i]-a[i]);
            a[i]=point[i];b[i]=point[i];
        }'''
assert b.count(old)==1
b=b.replace(old,new,1)
p=OUT/'candidate-source/src/search/optimize.cpp';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(b)
ref=a.replace('namespace aioi {','namespace aioi_p09_baseline {\nusing aioi::VectorMaximum;using aioi::ScalarMaximum;',1)
(OUT/'frozen_baseline.cpp').write_text(ref)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/search/optimize.cpp',tofile='b/src/search/optimize.cpp')))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(OUT/'preparation.json').write_text(json.dumps({'status':'prepared_unbuilt_unmeasured','hashes':{str(p.relative_to(ROOT)):sha(p) for p in [BASE,p,OUT/'frozen_baseline.cpp',ROOT/'docs/performance_round2_20261023/09_optimizer_scratch/registration.json']}},indent=2)+'\n')
