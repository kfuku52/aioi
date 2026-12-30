#pragma once
#include "aioi/tree.hpp"
#include <array>
#include <atomic>
#include <memory>
#include <new>
#include <stdexcept>
#include <type_traits>
#include <vector>

namespace aioi::detail {
int probe_protein_projection(const std::array<std::array<double,400>,4>& matrix,
                             const std::array<double,80>& input,std::array<double,80>& output);
template<unsigned States>
int probe_spr_product(const std::array<double,4*States>& a,const std::array<double,4*States>& b,
                      std::array<double,4*States>& output);
}

// The coordinator observes optional allocations and dispatch widths.
// Worker fault injection reads only the immutable fault selection.
namespace panel_test {
struct Probe {
    enum Fault { none, scales, hints, measured, outside, scale_cache, components, threads, range,
                 source, source_worker, source_view, warm_worker };
    static inline thread_local Probe* active=nullptr;
    Fault fault;
    std::size_t nodes,patterns;
    // The coordinator totals per-cut full projections avoided on a
    // completed exact pass, including only real sites in a partial block.
    std::size_t restored_sites=0;
    std::size_t source_bytes=0;
    bool try_dense=false,deny_dense=false;
    std::size_t dense_available=0,dense_bytes=0,dense_hits=0,dense_builds=0;
    std::size_t omitted_tips=0;
    std::atomic_size_t full_hits=0,full_builds=0,half_hits=0,half_builds=0;
    std::size_t range_lanes=0,source_lanes=0,cut_lanes=0;
    bool bank=false,shared=false,indexed=false,denied=false;
    Probe(Fault f,std::size_t n,std::size_t sites):fault(f),nodes(n),patterns(sites) {active=this;}
    ~Probe() {active=nullptr;}
    void allocate_dense(std::size_t bytes) {
        dense_bytes=bytes;
        if(deny_dense) throw std::bad_alloc();
    }
    void allocate_source(std::size_t bytes) {
        source_bytes=bytes;
        if(fault==source) {
            denied=true;
            throw std::bad_alloc();
        }
    }
    // Before dispatch mark only scratch belonging to published hits. A
    // copy would overwrite the marker, and a stale scratch read would
    // feed a negative value to the independent score comparison.
    template<class Row>
    static void mark_hit(Row* scratch,std::size_t width) {
        for(std::size_t i=0;i<width;++i) scratch[i].values[0][0]=-1.;
    }
    template<class Row>
    void source_row(std::size_t first,std::size_t last,bool full_hit,bool midpoint,bool half_hit,
                    const Row* above,const Row* middle) {
        (full_hit?full_hits:full_builds).fetch_add(last-first,std::memory_order_relaxed);
        if(midpoint) (half_hit?half_hits:half_builds).fetch_add(last-first,std::memory_order_relaxed);
        if(fault==source_view) for(auto i=first;i<last;++i) {
            if((full_hit && above[i].values[0][0]!=-1.) || (half_hit && middle[i].values[0][0]!=-1.))
                throw std::runtime_error("Warm source projection copied into scratch");
        }
        if(fault==source_worker && first && !full_hit) throw std::bad_alloc();
        if(fault==warm_worker && first && full_hit) throw std::bad_alloc();
    }
    void inspect(std::size_t bytes) {
        // A whole number of LG sites fits in the 160 MiB allocation.
        const bool rows=bytes>(159u<<20) && bytes<=(160u<<20);
        bank|=rows;
        // The shared ancestor index is allocated after the measured rows.
        const bool index=bank && bytes==nodes*sizeof(std::size_t);
        shared|=index;
        const bool table=bytes>=nodes*patterns && bytes<=(nodes+15)*patterns;
        // Large transfer panels pad the last set of path scales to eight sites.
        const bool all_scales=bytes==nodes*((patterns+7)/8*8)*2*sizeof(int);
        indexed|=bytes==nodes*2*sizeof(aioi::NodeId);
        if(!denied && (fault==scales || (fault==hints && table) || (fault==scale_cache && all_scales) ||
                       (fault==components && indexed) ||
                       (fault==measured && rows) || (fault==outside && index))) {
            denied=true;
            throw std::bad_alloc();
        }
    }
};

template<class T>
void inspect_allocation(std::size_t count) {
    if(auto* probe=Probe::active) probe->inspect(count*sizeof(T));
}

template<class T>
struct Allocator {
    using value_type=T;
    Allocator()=default;
    template<class U> Allocator(const Allocator<U>&) noexcept {}
    template<class U> bool operator==(const Allocator<U>&) const noexcept {return true;}

    T* allocate(std::size_t count) {
        inspect_allocation<T>(count);
        return std::allocator<T>{}.allocate(count);
    }
    void deallocate(T* data,std::size_t count) noexcept {
        std::allocator<T>{}.deallocate(data,count);
    }
};

template<class T>
using vector=std::vector<T,Allocator<T>>;

template<class Array>
std::unique_ptr<Array> make_unique_for_overwrite(std::size_t count) {
    inspect_allocation<std::remove_extent_t<Array>>(count);
    return std::make_unique_for_overwrite<Array>(count);
}
}
