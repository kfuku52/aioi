#pragma once
#include "aioi/tree.hpp"
#include <memory>
#include <new>
#include <type_traits>
#include <vector>

// The coordinator observes optional allocations and dispatch widths.
// Worker fault injection reads only the immutable fault selection.
namespace panel_test {
struct Probe {
    enum Fault { none, scales, hints, measured, outside, scale_cache, components, threads, range };
    static inline thread_local Probe* active=nullptr;
    Fault fault;
    std::size_t nodes,patterns;
    // The coordinator totals per-cut full projections avoided on a
    // completed exact pass, including only real sites in a partial block.
    std::size_t restored_sites=0;
    std::size_t range_lanes=0,source_lanes=0,cut_lanes=0;
    bool bank=false,shared=false,indexed=false,denied=false;
    Probe(Fault f,std::size_t n,std::size_t sites):fault(f),nodes(n),patterns(sites) {active=this;}
    ~Probe() {active=nullptr;}
    void inspect(std::size_t bytes) {
        // A whole number of LG sites fits in the 160 MiB allocation.
        const bool rows=bytes>(159u<<20) && bytes<=(160u<<20);
        bank|=rows;
        // The shared ancestor index is allocated after the measured rows.
        const bool index=bank && bytes==nodes*sizeof(std::size_t);
        shared|=index;
        const bool table=bytes>=nodes*patterns && bytes<=(nodes+15)*patterns;
        const bool all_scales=bytes==nodes*patterns*2*sizeof(int);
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
