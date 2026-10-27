"""Attach lazily computed recipient means to immutable numeric inside owners."""
import difflib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'benchmarks/results/recipient-means-cache-20261027'
PATCH = []

def edit(relative, replacements):
    original = (OUT / 'baseline-source' / relative).read_text()
    text = original
    for old, new in replacements:
        assert text.count(old) == 1, old[:100]
        text = text.replace(old, new)
    (OUT / 'candidate-source' / relative).write_text(text)
    PATCH.extend(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
        fromfile='a/' + relative, tofile='b/' + relative))

edit('include/aioi/reconciliation.hpp', [
    ('    Inside join(const Inside&, const Inside&) const;',
     '    Inside join(const Inside&, const Inside&) const;'),
    ('    struct Impl;', '    Inside join_with_means(const Inside&,const Inside&,const std::vector<double>&,const std::vector<double>&) const;\n    struct Impl;')])
edit('src/reconciliation/undated.cpp', [
    ('struct CachedInside {Inside inside;std::uint64_t token=0;};',
     'struct CachedInside {Inside inside;std::uint64_t token=0;mutable std::shared_ptr<const std::vector<double>> recipient_summary;};'),
    ('    static std::size_t inside_bytes(const Inside& value) {\n        return sizeof(CachedInside)+value.values.size()*sizeof(double)+value.counts.size()*sizeof(unsigned)+64;',
     '    std::size_t inside_bytes(const Inside& value) const {\n        // Reserve the full sidecar before retention, even while its computation\n        // is deferred. Each numeric owner is private to one rate generation.\n        const auto summary=triangular?0:value.values.size()*sizeof(double)+sizeof(std::vector<double>)+32;\n        return sizeof(CachedInside)+summary+value.values.size()*sizeof(double)+value.counts.size()*sizeof(unsigned)+64;'),
    ('Inside UndatedDtl::join(const Inside& u,const Inside& v) const {\n    const auto& p=*impl_;Inside result;',
     'Inside UndatedDtl::join(const Inside& u,const Inside& v) const {\n    const auto& p=*impl_;std::vector<double> um_storage,vm_storage;\n    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;\n    p.recipient_pair_means(u.values,v.values,um,vm);\n    return join_with_means(u,v,um,vm);\n}\nInside UndatedDtl::join_with_means(const Inside& u,const Inside& v,const std::vector<double>& um,const std::vector<double>& vm) const {\n    const auto& p=*impl_;Inside result;'),
    ('    std::vector<double> source(p.n,0),um_storage,vm_storage;\n    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;\n    p.recipient_pair_means(u.values,v.values,um,vm);',
     '    std::vector<double> source(p.n,0);'),
    ('        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{join(u->inside,v->inside),impl_->next_token++});',
     '        auto joined=[&]() {\n            if(impl_->triangular) return join(u->inside,v->inside);\n            // Summaries follow the same scalar/paired arithmetic as a fresh join.\n            // Raw B and channel-applied F have distinct immutable owners.\n            if(!u->recipient_summary&&!v->recipient_summary) {\n                std::vector<double> um,vm;impl_->recipient_pair_means(u->inside.values,v->inside.values,um,vm);\n                u->recipient_summary=std::make_shared<const std::vector<double>>(std::move(um));\n                v->recipient_summary=std::make_shared<const std::vector<double>>(std::move(vm));\n            } else {\n                if(!u->recipient_summary) u->recipient_summary=std::make_shared<const std::vector<double>>(impl_->recipient_means(u->inside.values));\n                if(!v->recipient_summary) v->recipient_summary=std::make_shared<const std::vector<double>>(impl_->recipient_means(v->inside.values));\n            }\n            return join_with_means(u->inside,v->inside,*u->recipient_summary,*v->recipient_summary);\n        };\n        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{joined(),impl_->next_token++});'),
    ('Impl::inside_bytes(value->inside)', 'impl_->inside_bytes(value->inside)'),
    ('Impl::inside_bytes(f[id]->inside)', 'impl_->inside_bytes(f[id]->inside)'),
    ('Impl::inside_bytes(value.inside)', 'impl_->inside_bytes(value.inside)'),
    ('Impl::inside_bytes(f[id].inside)', 'impl_->inside_bytes(f[id].inside)')])
(OUT / 'candidate.patch').write_text(''.join(PATCH))
print('Prepared recipient-summary-only candidate')
