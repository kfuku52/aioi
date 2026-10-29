"""Lazy, deep-copyable batch scratch preserves the scalar retained-memory contract."""
import difflib
import shutil
from run import BASE
src=BASE/'abcd3-source';dst=BASE/'abcd4-source'
shutil.copytree(src,dst)
p=dst/'include/aioi/detail/tree_transfer_solve.hpp';s=p.read_text().replace('#include <array>','#include <array>\n#include <memory>')
old='    mutable std::array<std::vector<BatchRow>,5> batch_workspace_;'
new='''    using BatchRows=std::array<std::vector<BatchRow>,5>;
    // Scalar users retain only the owner; copying a solver owns separate scratch.
    struct BatchStorage {
        std::unique_ptr<BatchRows> data;
        BatchStorage()=default;
        BatchStorage(const BatchStorage& other)
            :data(other.data?std::make_unique<BatchRows>(*other.data):nullptr) {}
        BatchStorage& operator=(const BatchStorage& other) {
            if(this!=&other) {auto copy=other.data?std::make_unique<BatchRows>(*other.data):nullptr;data=std::move(copy);}
            return *this;
        }
        BatchStorage(BatchStorage&&) noexcept=default;
        BatchStorage& operator=(BatchStorage&&) noexcept=default;
        BatchRows& get() {if(!data)data=std::make_unique<BatchRows>();return *data;}
    };
    mutable BatchStorage batch_workspace_;'''
assert s.count(old)==1;p.write_text(s.replace(old,new))
p=dst/'src/numerics/tree_transfer_solve.cpp';s=p.read_text()
s=s.replace('    auto& node=batch_workspace_[0];auto& total=batch_workspace_[1];','    auto& workspace=batch_workspace_.get();\n    auto& node=workspace[0];auto& total=workspace[1];')
s=s.replace('batch_workspace_[','workspace[').replace('for(auto& vector:batch_workspace_)','for(auto& vector:workspace)')
s=s.replace('    for(const auto& vector:batch_workspace_) bytes+=vector.capacity()*sizeof(BatchRow);',
'''    if(batch_workspace_.data) {
        bytes+=sizeof(BatchRows);
        for(const auto& vector:*batch_workspace_.data) bytes+=vector.capacity()*sizeof(BatchRow);
    }''')
p.write_text(s)
patch=[]
for name in ['include/aioi/reconciliation.hpp','include/aioi/detail/tree_transfer_solve.hpp','src/reconciliation/undated.cpp','src/numerics/tree_transfer_solve.cpp']:
    a=(BASE/'baseline-source'/name).read_text();b=(dst/name).read_text()
    patch.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(BASE/'abcd4.patch').write_text(''.join(patch))
print(dst)
