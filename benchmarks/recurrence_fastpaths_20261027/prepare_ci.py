"""Integrate bounded independent raw-join batches without reordering cache effects."""
import argparse
import difflib
from pathlib import Path
import shutil
from run import ROOT,HERE,BASE

p=argparse.ArgumentParser();p.add_argument('variant',choices=['ci','abcd']);o=p.parse_args()
origin=BASE/('c-source' if o.variant=='ci' else 'abd-source');dest=BASE/(o.variant+'-source')
shutil.copytree(origin,dest)
if o.variant=='abcd':
    for name in ['include/aioi/detail/tree_transfer_solve.hpp','src/numerics/tree_transfer_solve.cpp']:
        shutil.copy2(BASE/'c-source'/name,dest/name)
header=dest/'include/aioi/reconciliation.hpp';s=header.read_text();assert s.count('    struct Impl;')==1
s=s.replace('    struct Impl;','    Inside join_source(const Inside&,const Inside&) const;\n    struct Impl;');header.write_text(s)
path=dest/'src/reconciliation/undated.cpp';s=path.read_text()
start=s.index('Inside UndatedDtl::join(const Inside& u,const Inside& v) const {');end=s.index('double UndatedDtl::log_probability',start)
body=s[start:end]
body=body.replace('Inside UndatedDtl::join(const Inside& u,const Inside& v) const {',
'''Inside UndatedDtl::join(const Inside& u,const Inside& v) const {
    auto result=join_source(u,v);result.values=impl_->solve(std::move(result.values));normalize(result);return result;
}
Inside UndatedDtl::join_source(const Inside& u,const Inside& v) const {''',1)
old='    result.values=p.solve(std::move(source));normalize(result);return result;'
assert body.count(old)==1;body=body.replace(old,'    result.values=std::move(source);return result;')
s=s[:start]+body+s[end:]
anchor='    auto b=[&](const Impl::Value& u,const Impl::Value& v)->Impl::Value {'
assert s.count(anchor)==1
batch=(HERE/'stage_joins.inc').read_text()
s=s.replace(anchor,batch+'\n'+anchor)
old='        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{join(u->inside,v->inside),impl_->next_token++});'
new='''        auto joined=[&]() {
            for(std::size_t i=0;i<pending_count;++i) if(pending[i].ready&&pending[i].key==key) {
                pending[i].ready=false;return std::move(pending[i].inside);
            }
            return join(u->inside,v->inside);
        };
        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{joined(),impl_->next_token++});'''
assert s.count(old)==1;s=s.replace(old,new)
anchor='            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());\n            // A binary node has the base term'
assert s.count(anchor)==1;s=s.replace(anchor,'            stage_joins(l,r);\n'+anchor)
path.write_text(s)
patch=[]
for name in ['include/aioi/reconciliation.hpp','include/aioi/detail/tree_transfer_solve.hpp','src/reconciliation/undated.cpp','src/numerics/tree_transfer_solve.cpp']:
    a=(BASE/'baseline-source'/name).read_text();b=(dest/name).read_text()
    patch.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(BASE/(o.variant+'.patch')).write_text(''.join(patch));print('Prepared',o.variant)
