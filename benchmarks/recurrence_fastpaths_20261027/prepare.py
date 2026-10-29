"""Independent overlays; do not change the active product before adoption."""
import argparse
import difflib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/recurrence-fastpaths-20261027'
p=argparse.ArgumentParser();p.add_argument('variant',choices=['a','b','c','d','abd']);o=p.parse_args()
dest=OUT/(o.variant+'-source');shutil.copytree(OUT/'baseline-source',dest)
patch=[]
def edit(relative,replacements):
    path=dest/relative;original=path.read_text();text=original
    for old,new in replacements:
        assert text.count(old)==1,old[:100]
        text=text.replace(old,new)
    path.write_text(text)
    patch.extend(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))

changes=[]
if 'a' in o.variant:
    changes.extend([
        ('    p.recipient_pair_means(u.values,v.values,um,vm);\n    for(std::size_t i=0;i<p.n;++i) {\n        const double wu=um[i],wv=vm[i];',
         '    // Exact zero transfer has no recipient contribution. Keep the\n    // gradient evaluator separate: its transfer derivative still needs W.\n    if(!p.triangular) p.recipient_pair_means(u.values,v.values,um,vm);\n    for(std::size_t i=0;i<p.n;++i) {\n        const double wu=p.triangular?0:um[i],wv=p.triangular?0:vm[i];')])
if 'b' in o.variant:
    changes.extend([
        ('            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());\n            // A binary node has the base term',
         '            if(eta==0) {\n                ++score.bilinear_operations;++impl_->cache_stats.joins;timing_count(TimingCounter::dtl_joins);\n                // The historical uncached raw B consumes an identity before F.\n                // Preserve that identity sequence while transferring the already\n                // normalized result directly to the distinct F owner.\n                auto joined=join(f[l]->inside,f[r]->inside);++impl_->next_token;\n                f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{std::move(joined),impl_->next_token++});\n            } else {\n            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());\n            // A binary node has the base term'),
        ('            f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{add_term_views(std::span(terms).first(term_count)),impl_->next_token++});\n        }',
         '            f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{add_term_views(std::span(terms).first(term_count)),impl_->next_token++});\n            }\n        }')])
if 'd' in o.variant:
    changes.extend([
        ('        e=solve_extinction(false);e_ext=solve_extinction(true);',
         '        e=solve_extinction(false);\n        // At exact complete detection the observed and biological boundary\n        // conditions coincide. Retain the independent reference computation.\n        bool complete_detection=optimized;\n        for(std::size_t i=0;i<n&&complete_detection;++i) if(s.nodes[i].leaf()&&rho[i]!=1) complete_detection=false;\n        e_ext=complete_detection?e:solve_extinction(true);')])
if changes:edit('src/reconciliation/undated.cpp',changes)
if o.variant=='c':
    edit('include/aioi/detail/tree_transfer_solve.hpp',[
        ('#include "aioi/tree.hpp"','#include "aioi/tree.hpp"\n#include <array>'),
        ('    std::size_t working_memory_bytes() const;',
         '    std::vector<std::vector<double>> solve_many(const std::vector<std::vector<double>>&,double tolerance=1e-10) const;\n    std::size_t working_memory_bytes() const;'),
        ('    bool provably_non_m_matrix',
         '    using BatchRow=std::array<long double,8>;\n    mutable std::array<std::vector<BatchRow>,5> batch_workspace_;\n    bool provably_non_m_matrix')])
    body=(Path(__file__).with_name('batch_impl.inc')).read_text()
    edit('src/numerics/tree_transfer_solve.cpp',[
        ('std::size_t TreeTransferSolve::working_memory_bytes() const {',body+'\nstd::size_t TreeTransferSolve::working_memory_bytes() const {'),
        ('    return bytes;\n}',
         '    for(const auto& vector:batch_workspace_) bytes+=vector.capacity()*sizeof(BatchRow);\n    return bytes;\n}')])
(OUT/(o.variant+'.patch')).write_text(''.join(patch))
print('Prepared',o.variant)
