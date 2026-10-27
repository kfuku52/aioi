"""Remove batch result allocation using owned RHS and exact failure restoration."""
import argparse
import difflib
from pathlib import Path
import shutil
from run import ROOT,HERE,BASE

p=argparse.ArgumentParser();p.add_argument('variant',choices=['ci2','abcd2']);o=p.parse_args()
origin=BASE/('ci-source' if o.variant=='ci2' else 'abcd-source');dest=BASE/(o.variant+'-source')
shutil.copytree(origin,dest)
header=dest/'include/aioi/detail/tree_transfer_solve.hpp';s=header.read_text()
needle='    std::size_t working_memory_bytes() const;'
assert s.count(needle)==1
s=s.replace(needle,'    void solve_many_inplace(std::vector<std::vector<double>>&,double tolerance=1e-10) const;\n'+needle);header.write_text(s)
path=dest/'src/numerics/tree_transfer_solve.cpp';s=path.read_text()
start=s.index('std::vector<std::vector<double>> TreeTransferSolve::solve_many(');end=s.index('std::size_t TreeTransferSolve::working_memory_bytes()',start)
body=s[start:end];prefix_end=body.index('    // Independent RHS lanes')
prefix=body[:prefix_end]
wrapper=prefix+'    auto result=sources;solve_many_inplace(result,tolerance);return result;\n}\n'
inplace=body.replace('std::vector<std::vector<double>> TreeTransferSolve::solve_many(const std::vector<std::vector<double>>& sources,double tolerance) const {',
    'void TreeTransferSolve::solve_many_inplace(std::vector<std::vector<double>>& result,double tolerance) const {\n    const auto& sources=result;',1)
inplace=inplace.replace('    if(!width) return {};','    if(!width) return;',1)
inplace=inplace.replace('    auto result=sources;\n','',1)
anchor='    for(auto it=forks_.rbegin();it!=forks_.rend();++it) for(std::size_t k=0;k<width;++k) {\n        const auto id=it->id;\n        result[k][id]='
assert inplace.count(anchor)==1
snapshot='''    // Postorder totals are dead. Retain exact original doubles in their
    // existing lanes, avoiding a second owned RHS allocation for each result.
    for(std::size_t id=0;id<size_;++id) for(std::size_t k=0;k<width;++k) total[id][k]=sources[k][id];
    struct RestoreBatch {
        std::vector<std::vector<double>>& result;const std::vector<BatchRow>& original;
        std::size_t width;bool committed=false;
        ~RestoreBatch() {if(!committed) for(std::size_t k=0;k<width;++k)
            for(std::size_t id=0;id<result[k].size();++id) result[k][id]=static_cast<double>(original[id][k]);}
    } restore{result,total,width};
'''
inplace=inplace.replace(anchor,snapshot+anchor)
inplace=inplace.replace('value-sources[k][id]','value-total[id][k]')
assert inplace.count('    return result;')==1
inplace=inplace.replace('    return result;','    restore.committed=true;')
s=s[:start]+wrapper+inplace+s[end:];path.write_text(s)
path=dest/'src/reconciliation/undated.cpp';s=path.read_text();needle='            solved=impl_->tree_solver->solve_many(rhs,1e-12);'
assert s.count(needle)==1;s=s.replace(needle,'            impl_->tree_solver->solve_many_inplace(rhs,1e-12);solved=std::move(rhs);');path.write_text(s)
patch=[]
for name in ['include/aioi/reconciliation.hpp','include/aioi/detail/tree_transfer_solve.hpp','src/reconciliation/undated.cpp','src/numerics/tree_transfer_solve.cpp']:
    a=(BASE/'baseline-source'/name).read_text();b=(dest/name).read_text()
    patch.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(BASE/(o.variant+'.patch')).write_text(''.join(patch));print('Prepared',o.variant)
