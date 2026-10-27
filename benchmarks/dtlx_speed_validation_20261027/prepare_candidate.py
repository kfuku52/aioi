"""Apply isolated experiments to the frozen candidate, never the live tree."""
import argparse
import difflib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/dtlx-speed-validation-20261027'
p=argparse.ArgumentParser();p.add_argument('variant',choices=['a','b','ab','c']);o=p.parse_args()
relative=Path('src/reconciliation/undated.cpp')
original=(OUT/'baseline-source'/relative).read_text();text=original
def replace(old,new):
    global text
    assert text.count(old)==1,old[:80]
    text=text.replace(old,new)
if 'a' in o.variant:
    replace('const bool prepared=lazy&&consecutive&&impl_->prepare_frontier',
        '// A live producer revision certifies the same immutable candidate\n'
        '    // during eta trials, including the non-lazy small-tree evaluator.\n'
        '    // Changed revisions still require the lazy frontier or full checks.\n'
        '    const bool prepared=consecutive&&(lazy||view->revision_==impl_->prepared_revision)&&impl_->prepare_frontier')
if 'b' in o.variant or o.variant=='c':
    replace('#include <span>','#include <span>\n#include <unordered_map>')
    replace('    struct CompactEntry {ShapePtr shape;Value value;};',
        '    struct CompactEntry {ShapePtr shape;Value value;};\n'
        '    struct PairHash {\n'
        '        std::size_t operator()(const std::pair<std::uint64_t,std::uint64_t>& key) const noexcept {\n'
        '            return static_cast<std::size_t>(key.first^(key.second+0x9e3779b97f4a7c15ULL+(key.first<<6)+(key.first>>2)));\n'
        '        }\n'
        '    };')
    replace('std::map<std::pair<std::uint64_t,std::uint64_t>,CompactEntry> compact_cache;',
        'std::unordered_map<std::pair<std::uint64_t,std::uint64_t>,CompactEntry,PairHash> compact_cache;')
    replace('std::map<std::pair<std::uint64_t,std::uint64_t>,Value> compact_raw;',
        'std::unordered_map<std::pair<std::uint64_t,std::uint64_t>,Value,PairHash> compact_raw;')
    replace('    using CacheKey=std::tuple<bool,std::uint64_t,std::uint64_t>;',
        '    using CacheKey=std::tuple<bool,std::uint64_t,std::uint64_t>;\n'
        '    struct AgeHash {\n'
        '        std::size_t operator()(const CacheKey& key) const noexcept {\n'
        '            return PairHash{}({std::get<1>(key),std::get<2>(key)})^(std::get<0>(key)?0x517cc1b727220a95ULL:0);\n'
        '        }\n'
        '    };')
    replace('std::map<CacheKey,CacheAge> cache_ages;',
        'std::unordered_map<CacheKey,CacheAge,AgeHash> cache_ages;')
    replace('const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;',
        'const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;\n'
        '    // Entries retain the conservative legacy charge and eviction order.\n'
        '    // Bucket arrays remain allocated after clear and are reported too.\n'
        '    for(auto buckets:{p.compact_cache.bucket_count(),p.compact_raw.bucket_count(),p.cache_ages.bucket_count()})\n'
        '        if(buckets>1) bytes+=buckets*sizeof(void*);')
if o.variant=='c':
    start=text.index('    struct CompactEntry {ShapePtr shape;Value value;};')
    end=text.index('    // Weak interning',start)
    replacement='''    using CacheKey=std::tuple<bool,std::uint64_t,std::uint64_t>;
    struct CacheAge {std::size_t bytes=0;std::list<CacheKey>::iterator position{};};
    struct CompactEntry {ShapePtr shape;Value value;CacheAge age;};
    struct RawEntry {Value value;CacheAge age;};
    struct PairHash {
        std::size_t operator()(const std::pair<std::uint64_t,std::uint64_t>& key) const noexcept {
            return static_cast<std::size_t>(key.first^(key.second+0x9e3779b97f4a7c15ULL+(key.first<<6)+(key.first>>2)));
        }
    };
    mutable std::unordered_map<std::pair<std::uint64_t,std::uint64_t>,CompactEntry,PairHash> compact_cache;
    mutable std::unordered_map<std::pair<std::uint64_t,std::uint64_t>,RawEntry,PairHash> compact_raw;
    mutable std::list<CacheKey> cache_lru;
    mutable bool use_lru=false;
    void touch_cache(const CacheAge& age) const {
        if(use_lru) cache_lru.splice(cache_lru.end(),cache_lru,age.position);
    }
    template<class Table,class Entry>
    void store_cache(Table& table,const std::pair<std::uint64_t,std::uint64_t>& key,Entry entry,
                     std::size_t bytes,bool raw) const {
        // The age lives with its cache entry, avoiding a second lookup on hits.
        // Prepare the LRU node first and undo it if hash insertion allocates or
        // throws. Never leave an entry without its age or charge it twice.
        if(use_lru) {
            cache_lru.emplace_back(raw,key.first,key.second);
            entry.age={bytes,std::prev(cache_lru.end())};
        }
        try {
            const auto inserted=table.emplace(key,std::move(entry)).second;
            if(inserted) cache_stats.bytes+=bytes;
            else if(use_lru) cache_lru.pop_back();
        } catch(...) {
            if(use_lru) cache_lru.pop_back();
            throw;
        }
    }
'''
    text=text[:start]+replacement+text[end:]
    replace('''                const auto key=cache_lru.front();const auto age=cache_ages.find(key);
                const auto pair=std::make_pair(std::get<1>(key),std::get<2>(key));
                if(std::get<0>(key)) compact_raw.erase(pair);else compact_cache.erase(pair);
                cache_stats.bytes-=age->second.bytes;cache_ages.erase(age);cache_lru.pop_front();''',
'''                const auto key=cache_lru.front();
                const auto pair=std::make_pair(std::get<1>(key),std::get<2>(key));
                if(std::get<0>(key)) {
                    const auto found=compact_raw.find(pair);cache_stats.bytes-=found->second.age.bytes;compact_raw.erase(found);
                } else {
                    const auto found=compact_cache.find(pair);cache_stats.bytes-=found->second.age.bytes;compact_cache.erase(found);
                }
                cache_lru.pop_front();''')
    replace('p.compact_cache.bucket_count(),p.compact_raw.bucket_count(),p.cache_ages.bucket_count()',
            'p.compact_cache.bucket_count(),p.compact_raw.bucket_count()')
    replace('impl_->touch_cache(true,key);','impl_->touch_cache(found->second.age);')
    replace('impl_->touch_cache(found->second.age);++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second;',
            'impl_->touch_cache(found->second.age);++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second.value;')
    replace('impl_->compact_raw.emplace(key,value);impl_->cache_stats.bytes+=bytes;impl_->remember_cache(true,key,bytes);',
            'impl_->store_cache(impl_->compact_raw,key,Impl::RawEntry{value,{}},bytes,true);')
    replace('impl_->touch_cache(false,key);','impl_->touch_cache(found->second.age);')
    replace('impl_->compact_cache.emplace(key,Impl::CompactEntry{shape,f[id]});impl_->cache_stats.bytes+=bytes;impl_->remember_cache(false,key,bytes);',
            'impl_->store_cache(impl_->compact_cache,key,Impl::CompactEntry{shape,f[id],{}},bytes,false);')
(OUT/'candidate-source'/relative).write_text(text)
(OUT/(o.variant+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/'+str(relative),tofile='b/'+str(relative))))
print(o.variant)
