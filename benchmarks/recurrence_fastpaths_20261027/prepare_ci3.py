"""Keep the original scalar hot path for workloads ineligible for batching."""
import argparse
import difflib
import shutil
from run import BASE

p=argparse.ArgumentParser();p.add_argument('variant',choices=['ci3','abcd3']);o=p.parse_args()
prior='ci2' if o.variant=='ci3' else 'abcd2';origin=BASE/(prior+'-source');dest=BASE/(o.variant+'-source')
shutil.copytree(origin,dest)
scalar=(BASE/('baseline-source' if o.variant=='ci3' else 'abd-source')/'src/reconciliation/undated.cpp').read_text()
start=scalar.index('Inside UndatedDtl::join(const Inside&');end=scalar.index('double UndatedDtl::log_probability',start)
body=scalar[start:end]
path=dest/'src/reconciliation/undated.cpp';s=path.read_text()
a=s.index('Inside UndatedDtl::join(const Inside&');b=s.index('Inside UndatedDtl::join_source(',a)
s=s[:a]+body+s[b:];path.write_text(s)
patch=[]
for name in ['include/aioi/reconciliation.hpp','include/aioi/detail/tree_transfer_solve.hpp','src/reconciliation/undated.cpp','src/numerics/tree_transfer_solve.cpp']:
    a=(BASE/'baseline-source'/name).read_text();b=(dest/name).read_text()
    patch.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(BASE/(o.variant+'.patch')).write_text(''.join(patch));print('Prepared',o.variant)
