"""Prepare compile-time isolated prototypes; leave product sources untouched."""
import difflib
import os
from pathlib import Path

OUT = Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
SOURCE = OUT / os.environ.get('AIOI_EXPERIMENT_SOURCE','experimental-source')
PATCH = []

def edit(name, replacements):
    old = (OUT / 'baseline-source' / name).read_text()
    text = old
    for anchor, replacement in replacements:
        assert text.count(anchor) == 1, (name, anchor[:150], text.count(anchor))
        text = text.replace(anchor, replacement)
    (SOURCE / name).write_text(text)
    PATCH.extend(difflib.unified_diff(old.splitlines(True), text.splitlines(True), fromfile='a/' + name, tofile='b/' + name))

edit('include/aioi/timing.hpp', [
    ('sequence_candidate_rows,count', 'sequence_candidate_rows,stream_hot_hits,stream_hot_stores,recipient_summary_hits,recipient_summary_stores,adaptive_cache_reclaims,count')])
# Counter serialization is positional, so register the matching names too.
edit('src/numerics/timing.cpp', [
    ('"sequence_candidate_rows"', '"sequence_candidate_rows","stream_hot_hits","stream_hot_stores","recipient_summary_hits","recipient_summary_stores","adaptive_cache_reclaims"')])

edit('include/aioi/memory.hpp', [
    ('    bool infer=false,optimize_branches=false,root_diagnostics=false;',
     '    bool infer=false,optimize_branches=false,root_diagnostics=false;\n    bool adaptive_allowed=false;'),
    ('    bool streaming=false,auto_cache_enlarged=false;',
     '    bool streaming=false,auto_cache_enlarged=false;\n    std::size_t stream_cache=0,initial_inside_cache=0,initial_inside_entries=0;\n    bool adaptive_allowed=false,adaptive_reclaimed=false;'),
    ('    void check() const;', '''    void check() const;
    void enter_root_scan() const noexcept {++root_scans_;}
    void leave_root_scan(std::size_t joins,std::size_t directional_hits) const noexcept;
'''),
    ('    MemoryPlan plan_;', '    mutable MemoryPlan plan_;\n    mutable std::size_t root_scans_=0;')])

edit('src/numerics/memory.cpp', [
    ('    const auto available=r.limit-p.fixed;', '    auto available=r.limit-p.fixed;'),
    ('    const auto full=mul(r.patterns,per_pattern);', '''    const auto full=mul(r.patterns,per_pattern);
#if AIOI_EXP_STREAM
    if(edges&&full>available) {
        // Cache only a bounded subset of internal rows across all blocks.
        // Reserve it before selecting the block width; do not oversubscribe.
        const auto metadata=mul(nodes,256);
        const auto row=add(mul(mul(r.patterns,r.categories),mul(r.states+1,8)),mul(r.patterns,16));
        const auto cap=std::min(available/4,std::size_t{128}*MiB);
        if(cap>metadata&&row<=cap-metadata&&available-cap>=per_pattern) {
            p.stream_cache=cap;available-=cap;
        }
    }
#endif'''),
    ('    p.sequence=mul(p.block_patterns,per_pattern);', '    p.sequence=add(mul(p.block_patterns,per_pattern),p.stream_cache);'),
    ('    return p;\n}\nstd::string MemoryPlan::json()', '''    p.initial_inside_cache=p.inside_cache;p.initial_inside_entries=p.inside_entries;
#if AIOI_EXP_ADAPTIVE
    p.adaptive_allowed=r.adaptive_allowed;
#endif
    return p;
}
std::string MemoryPlan::json()'''),
    ('    return out.str();\n}\nthread_local MemoryBudget*', '''    auto text=out.str();text.pop_back();
    text+=",\\"stream_partial_cache_bytes\\":"+std::to_string(stream_cache);
    text+=",\\"adaptive_cache_reclaimed\\":"+std::string(adaptive_reclaimed?"true":"false")+"}";
    return text;
}
void MemoryBudget::leave_root_scan(std::size_t joins,std::size_t hits) const noexcept {
    if(root_scans_) --root_scans_;
#if AIOI_EXP_ADAPTIVE
    // Single-way reclamation only after every directional scan has released
    // its owners. Two inside generations share the released root allowance.
    if(!root_scans_&&plan_.adaptive_allowed&&!plan_.adaptive_reclaimed&&plan_.root_cache&&joins>=128&&hits<=joins/10) {
        plan_.inside_cache+=plan_.root_cache/2;plan_.root_cache=0;
        plan_.inside_entries=std::min(std::size_t{32768},plan_.inside_cache/512);
        plan_.root_entries=0;plan_.adaptive_reclaimed=true;
        timing_count(TimingCounter::adaptive_cache_reclaims);
    }
#endif
}
thread_local MemoryBudget*'''),
    ('#include "aioi/error.hpp"', '#include "aioi/error.hpp"\n#include "aioi/timing.hpp"')])

edit('src/cli/analysis.cpp', [
    ('        auto plan=plan_memory(request);', '        request.adaptive_allowed=!supplied("--root-cache-mib")&&!supplied("--inside-cache-mib");\n        auto plan=plan_memory(request);')])

stream_fields = '''
#if AIOI_EXP_STREAM
    struct StreamRow {
        bool selected=false;
        std::vector<double> values,scales;
        std::vector<std::size_t> representatives;
        std::vector<std::uint64_t> tokens;
    };
    Impl* stream_owner=nullptr;std::size_t stream_offset=0,stream_calls=0;
    std::vector<StreamRow> stream_rows;
    void prepare_stream_keys(const Tree& tree) {
        const auto* budget=MemoryBudget::current();
        if(!incremental||!budget||!budget->plan().stream_cache) return;
        sequence_postorder(tree,evaluation_order);keys(tree,evaluation_order);++stream_calls;
        if(stream_rows.size()==tree.nodes.size()) return;
        stream_rows.clear();stream_rows.resize(tree.nodes.size());
        std::vector<std::size_t> leaves(tree.nodes.size(),1);
        auto remaining=budget->plan().stream_cache;
        const auto metadata=tree.nodes.size()*256;
        if(metadata>=remaining) return;
        remaining-=metadata;
        const auto count=patterns.masks.size(),cats=substitution.rates.size();
        const auto blocks=1+(count-1)/block_patterns;
        const auto bytes=count*(cats*(substitution.states+1)*8+sizeof(std::size_t))+blocks*8+128;
        // Bottom-up fixed admission keeps several small, relatively stable
        // internal clades instead of thrashing a cyclic block LRU.
        for(auto id:evaluation_order) if(!tree.nodes[id].leaf()) {
            const auto& c=tree.nodes[id].children;leaves[id]=leaves[c[0]]+leaves[c[1]];
            if(leaves[id]>=4&&bytes<=remaining) {stream_rows[id].selected=true;remaining-=bytes;}
        }
    }
    bool restore_stream(NodeId id,Key repeat_key,std::span<double> values,std::span<double> scales) {
        if(!stream_owner||id>=stream_owner->stream_rows.size()) return false;
        auto& row=stream_owner->stream_rows[id];const auto slot=stream_offset/stream_owner->block_patterns;
        if(slot>=row.tokens.size()||row.tokens[slot]!=stream_owner->node_tokens[id]) return false;
        const auto cats=substitution.rates.size(),states=substitution.states;
        std::copy_n(row.values.data()+stream_offset*cats*states,values.size(),values.data());
        std::copy_n(row.scales.data()+stream_offset*cats,scales.size(),scales.data());
        if(states==20&&patterns.masks.size()>=64) {
            auto& reps=native_representatives[id];reps.resize(patterns.masks.size());
            std::copy_n(row.representatives.data()+stream_offset,reps.size(),reps.data());
            native_representative_keys[id]=repeat_key;native_representative_tokens[id]=fresh_token();
        }
        timing_count(TimingCounter::stream_hot_hits);return true;
    }
    void store_stream(NodeId id) {
        if(!stream_owner||stream_owner->stream_calls<2||id>=stream_owner->stream_rows.size()) return;
        auto& row=stream_owner->stream_rows[id];if(!row.selected) return;
        const auto cats=substitution.rates.size(),states=substitution.states;
        if(row.tokens.empty()) {
            const auto count=stream_owner->patterns.masks.size();
            row.values.resize(count*cats*states);row.scales.resize(count*cats);row.representatives.resize(count);
            row.tokens.assign(1+(count-1)/stream_owner->block_patterns,0);
        }
        const auto slot=stream_offset/stream_owner->block_patterns;row.tokens[slot]=0;
        std::copy(native_partials[id].begin(),native_partials[id].end(),row.values.begin()+static_cast<std::ptrdiff_t>(stream_offset*cats*states));
        std::copy(native_scales[id].begin(),native_scales[id].end(),row.scales.begin()+static_cast<std::ptrdiff_t>(stream_offset*cats));
        if(states==20&&patterns.masks.size()>=64) std::copy(native_representatives[id].begin(),native_representatives[id].end(),row.representatives.begin()+static_cast<std::ptrdiff_t>(stream_offset));
        row.tokens[slot]=stream_owner->node_tokens[id];timing_count(TimingCounter::stream_hot_stores);
    }
#endif
'''
edit('src/sequence/likelihood.cpp', [
    ('    std::vector<Message> incoming,outgoing;', '    std::vector<Message> incoming,outgoing;\n' + stream_fields),
    ('            timing_count(TimingCounter::native_partials);\n            auto values=native_partials[id];auto scales=native_scales[id];std::fill(values.begin(),values.end(),0);std::fill(scales.begin(),scales.end(),0);',
     '            auto values=native_partials[id];auto scales=native_scales[id];'),
    ('            if(use_repeats && (!native_representative_tokens[id]', '''#if AIOI_EXP_STREAM
            if(restore_stream(id,repeat_key,values,scales)) {native_keys[id]=node_tokens[id];continue;}
#endif
            timing_count(TimingCounter::native_partials);
            std::fill(values.begin(),values.end(),0);std::fill(scales.begin(),scales.end(),0);
            if(use_repeats && (!native_representative_tokens[id]'''),
    ('            native_keys[id]=node_tokens[id];\n        }', '''            native_keys[id]=node_tokens[id];
#if AIOI_EXP_STREAM
            store_stream(id);
#endif
        }'''),
    ('                block_begin=begin;return *block;', '''#if AIOI_EXP_STREAM
                worker.stream_owner=this;worker.stream_offset=begin;
#endif
                block_begin=begin;return *block;'''),
    ('        block_begin=begin;backend="site-blocked:"+block->backend();return *block;', '''#if AIOI_EXP_STREAM
        block->impl_->stream_owner=this;block->impl_->stream_offset=begin;
#endif
        block_begin=begin;backend="site-blocked:"+block->backend();return *block;'''),
    ('    void release_workspace() noexcept {\n        block.reset();', '''    void release_workspace() noexcept {
#if AIOI_EXP_STREAM
        std::vector<StreamRow>{}.swap(stream_rows);stream_calls=0;
#endif
        block.reset();'''),
    ('    if(impl_->block_patterns) {\n        impl_->block.reset();', '''    if(impl_->block_patterns) {
#if AIOI_EXP_STREAM
        std::vector<Impl::StreamRow>{}.swap(impl_->stream_rows);impl_->stream_calls=0;
#endif
        impl_->block.reset();'''),
    ('    if(impl_->block_patterns) {\n        const auto cats=s.rates.size()', '''    if(impl_->block_patterns) {
#if AIOI_EXP_STREAM
        impl_->prepare_stream_keys(tree);
#endif
        const auto cats=s.rates.size()'''),
    ('    if(impl_->block_patterns) {\n        double result=ordered_accumulator?*ordered_accumulator:0;', '''    if(impl_->block_patterns) {
#if AIOI_EXP_STREAM
        impl_->prepare_stream_keys(tree);
#endif
        double result=ordered_accumulator?*ordered_accumulator:0;''')])

edit('include/aioi/reconciliation.hpp', [
    ('    struct Impl;', '    Inside join_with_means(const Inside&,const Inside&,const std::vector<double>&,const std::vector<double>&) const;\n    struct Impl;')])

mean_fields = '''
#if AIOI_EXP_MEANS
    struct Summary {std::weak_ptr<const CachedInside> owner;std::vector<double> means;};
    mutable std::map<std::uint64_t,Summary> summaries;
    mutable std::size_t summary_bytes=0,summary_limit=0,summary_entries=0;
    void trim_summaries(std::size_t limit,std::size_t entries) const {
        summary_limit=limit;summary_entries=entries;
        // Expired weak owners never retain numeric insides. Bound their
        // summaries by FIFO admission instead of scanning the map per score.
        while(!summaries.empty()&&(summary_bytes>limit||summaries.size()>entries)) {
            auto it=summaries.begin();summary_bytes-=it->second.means.capacity()*8+128;summaries.erase(it);
        }
    }
    const std::vector<double>* summary(const Value& value) const {
        if(value->mean_uses<2) ++value->mean_uses;
        const auto found=summaries.find(value->token);
        if(found==summaries.end()||found->second.owner.lock()!=value) return nullptr;
        timing_count(TimingCounter::recipient_summary_hits);return &found->second.means;
    }
    void save_summary(const Value& value,const std::vector<double>& means) const {
        if(value->mean_uses<2||!summary_entries||summaries.contains(value->token)) return;
        const auto bytes=means.size()*8+128;if(bytes>summary_limit) return;
        while(!summaries.empty()&&(summary_bytes>summary_limit-bytes||summaries.size()>=summary_entries)) {
            auto it=summaries.begin();summary_bytes-=it->second.means.capacity()*8+128;summaries.erase(it);
        }
        Summary entry{value,means};const auto actual=entry.means.capacity()*8+128;
        if(actual>summary_limit) return;
        while(!summaries.empty()&&summary_bytes>summary_limit-actual) {
            auto it=summaries.begin();summary_bytes-=it->second.means.capacity()*8+128;summaries.erase(it);
        }
        summaries.emplace(value->token,std::move(entry));summary_bytes+=actual;
        timing_count(TimingCounter::recipient_summary_stores);
    }
#endif
    mutable const MemoryBudget* scan_budget=nullptr;
    mutable std::size_t scan_joins=0,scan_hits=0;
'''
edit('src/reconciliation/undated.cpp', [
    ('struct CachedInside {Inside inside;std::uint64_t token=0;};', '''struct CachedInside {Inside inside;std::uint64_t token=0;
#if AIOI_EXP_MEANS
        mutable unsigned char mean_uses=0;
#endif
    };'''),
    ('    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,Value> compact_raw;', '    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,Value> compact_raw;\n' + mean_fields),
    ('        limits.bytes=current_?std::min(limits.bytes,budget->plan().inside_cache):budget->plan().inside_cache;\n        limits.entries=current_?std::min(limits.entries,budget->plan().inside_entries):budget->plan().inside_entries;', '''#if AIOI_EXP_ADAPTIVE
        const bool original_scope=current_&&limits.bytes==budget->plan().initial_inside_cache&&limits.entries==budget->plan().initial_inside_entries;
        if(original_scope) {limits.bytes=budget->plan().inside_cache;limits.entries=budget->plan().inside_entries;}
        else
#endif
        {
            limits.bytes=current_?std::min(limits.bytes,budget->plan().inside_cache):budget->plan().inside_cache;
            limits.entries=current_?std::min(limits.entries,budget->plan().inside_entries):budget->plan().inside_entries;
        }'''),
    ('    p.clear_directions();p.root_reuse=p.root_graph(tree,p.root_layout,p.root_species);', '''    p.clear_directions();p.root_reuse=p.root_graph(tree,p.root_layout,p.root_species);
#if AIOI_EXP_ADAPTIVE
    if(p.root_reuse) if(const auto* budget=MemoryBudget::current()) {p.scan_budget=budget;p.scan_joins=p.cache_stats.joins;p.scan_hits=p.cache_stats.directional_hits;budget->enter_root_scan();}
#endif'''),
    ('void UndatedDtl::end_root_reuse() const {impl_->prepared_owner.reset();impl_->clear_directions();impl_->root_layout.clear();impl_->root_species.clear();impl_->root_reuse=false;}', '''void UndatedDtl::end_root_reuse() const {
    impl_->prepared_owner.reset();impl_->clear_directions();impl_->root_layout.clear();impl_->root_species.clear();impl_->root_reuse=false;
#if AIOI_EXP_ADAPTIVE
    if(impl_->scan_budget) {impl_->scan_budget->leave_root_scan(impl_->cache_stats.joins-impl_->scan_joins,impl_->cache_stats.directional_hits-impl_->scan_hits);impl_->scan_budget=nullptr;}
#endif
}'''),
    ('Inside UndatedDtl::join(const Inside& u,const Inside& v) const {\n    const auto& p=*impl_;Inside result;', '''Inside UndatedDtl::join(const Inside& u,const Inside& v) const {
    const auto& p=*impl_;std::vector<double> um_storage,vm_storage;
    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;
    p.recipient_pair_means(u.values,v.values,um,vm);
    return join_with_means(u,v,um,vm);
}
Inside UndatedDtl::join_with_means(const Inside& u,const Inside& v,const std::vector<double>& um,const std::vector<double>& vm) const {
    const auto& p=*impl_;Inside result;'''),
    ('    std::vector<double> source(p.n,0),um_storage,vm_storage;\n    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;\n    p.recipient_pair_means(u.values,v.values,um,vm);', '    std::vector<double> source(p.n,0);'),
    ('    const auto inside_limits=InsideCacheBudget::current();impl_->constrain_cache(inside_limits);\n    const bool lazy=', '''    auto inside_limits=InsideCacheBudget::current();
#if AIOI_EXP_MEANS
    const auto summary_limit=eta>0&&!impl_->triangular?inside_limits.bytes/8:0;
    const auto summary_entries=summary_limit?inside_limits.entries/8:0;
    impl_->trim_summaries(summary_limit,summary_entries);inside_limits.bytes-=summary_limit;
#endif
    impl_->constrain_cache(inside_limits);
    const bool lazy='''),
    ('        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{join(u->inside,v->inside),impl_->next_token++});', '''        auto joined=[&]() {
#if AIOI_EXP_MEANS
            if(eta>0&&!impl_->triangular&&impl_->summary_limit) {
                const auto* um=impl_->summary(u);const auto* vm=impl_->summary(v);
                if(!um&&!vm) {impl_->recipient_pair_means(u->inside.values,v->inside.values,impl_->join_means_left,impl_->join_means_right);um=&impl_->join_means_left;vm=&impl_->join_means_right;}
                else {if(!um) {impl_->recipient_means(u->inside.values,impl_->join_means_left);um=&impl_->join_means_left;}
                      if(!vm) {impl_->recipient_means(v->inside.values,impl_->join_means_right);vm=&impl_->join_means_right;}}
                auto result=join_with_means(u->inside,v->inside,*um,*vm);
                // Store only fresh scratch after all borrowed summaries have
                // been consumed. Eviction cannot invalidate this join's reads.
                if(um==&impl_->join_means_left) impl_->save_summary(u,*um);
                if(vm==&impl_->join_means_right) impl_->save_summary(v,*vm);
                return result;
            }
#endif
            return join(u->inside,v->inside);
        };
        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{joined(),impl_->next_token++});'''),
    ('    const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;', '''    const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;
#if AIOI_EXP_MEANS
    bytes+=p.summary_bytes;
#endif''')])

(OUT / (SOURCE.name+'.patch')).write_text(''.join(PATCH))
print('Prepared stream/means/adaptive prototypes; production sources unchanged', flush=True)
