#pragma once

#include "aioi/error.hpp"
#include "aioi/progress.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <future>
#include <system_error>

namespace aioi::detail {

constexpr unsigned max_rescue_width=4;
constexpr unsigned rescue_team_size=4; // Includes the candidate optimizer.
constexpr std::size_t rescue_depth_limit=256;
std::uint64_t rescue_available_memory();

// A finite Linux RLIMIT_AS covers existing mappings as well as new lanes.
// Check in pages first to avoid overflow or underflow at a reduced limit.
inline std::uint64_t rescue_memory_headroom(std::uint64_t available,std::uint64_t address_limit,
                                          std::uint64_t mapped_pages,std::uint64_t page_bytes) {
    if(!mapped_pages || !page_bytes || mapped_pages>address_limit/page_bytes) return 0;
    return std::min(available,address_limit-mapped_pages*page_bytes);
}

// Estimate additional storage, leaving the incumbent's caches in place.
// The size limits also bound every product below, even for hostile inputs.
inline unsigned rescue_width(unsigned threads,std::size_t count,std::size_t tips,
                             std::size_t sites,std::size_t states,std::uint64_t available) {
    if(threads<2*rescue_team_size || count<2 || tips<400 || tips>10000 ||
       !sites || sites>2048 || (states!=4 && states!=20)) return 0;
    const std::uint64_t nodes=2*tips-1;
    const bool beagle=tips<1000;
    const bool by_depth=tips>=500 && sites>=64;
    // No credit for cherry compression, compact BEAGLE tips or shared
    // transition matrices. Include both directions of outside messages.
    const auto inside=by_depth ? tips+64 : nodes;
    const auto outside=2*(by_depth ? rescue_depth_limit+1 : nodes);
    const auto rows=inside+outside+(beagle ? nodes : 0)+96; // cherry bank and edge scratch
    const auto partials=rows*sites*4*(states+1)*sizeof(double);
    const auto matrices=nodes*4*states*(states+1)*sizeof(double)*(beagle ? 2 : 1);
    // Site representatives, node metadata, projections, trees and thread stacks.
    const auto bytes=partials+matrices+nodes*(16*sites+2048)+(64ULL<<20);
    const auto per_lane=bytes+bytes/4;
    const auto budget=std::min<std::uint64_t>(16ULL<<30,available/2);
    if(threads>=4*rescue_team_size && count>=4 && per_lane<=budget/4) return 4;
    return per_lane<=budget/2 ? 2 : 0;
}

struct RescueWork {
    SearchResult result;
    TimingSession::WorkerMetrics metrics;
    unsigned workers=1;
};

// Launch only private jobs. Each batch partitions the *current* allowance,
// including the automatic per-round ceiling. A truncated pass is never a
// valid candidate: replay from that position with the true serial balance.
template<class Launch,class Retain>
std::size_t ordered_rescue(SearchResult& result,std::size_t limit,std::size_t branches,
                           std::size_t count,unsigned width,Launch launch,Retain retain) {
    if(width<2 || width>max_rescue_width || !branches) return 0;
    auto* timing=TimingSession::current();
    ProgressPhase phase("branch_optimization");
    ProgressWork progress("candidate",count);
    std::size_t consumed=0;
    try {
        while(count-consumed>=2 && result.evaluations<limit) {
            const auto batch=std::min<std::size_t>(width,count-consumed);
            const auto share=(limit-result.evaluations)/batch;
            // Even a stationary coordinate needs a derivative and a boundary.
            if(share/branches<2) break;
            std::array<std::future<RescueWork>,max_rescue_width> jobs;
            for(unsigned i=0;i<batch;++i) jobs[i]=launch(consumed+i,i,share);
            unsigned workers=0;
            for(unsigned i=0;i<batch;++i) {
                if(ProgressWork::enabled())
                    while(jobs[i].wait_for(std::chrono::milliseconds(250))==std::future_status::timeout)
                        progress_poll();
                auto work=jobs[i].get();
                auto& pass=work.result;
                if(pass.budget_exhausted || pass.evaluations>share) return consumed;
                // Retention may allocate. Publish counters only after it succeeds.
                retain(consumed,pass);
                result.evaluations+=pass.evaluations;
                result.branch_updates+=pass.branch_updates;
                ++result.rescue_candidates;
                ++consumed;
                workers+=work.workers;
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,workers);
                if(timing) timing->merge_worker(work.metrics,workers);
                progress.advance_candidate(pass.score);
            }
        }
    } catch(const std::bad_alloc&) {
        // std::launch::async futures join before the caller destroys any lane.
    } catch(const std::system_error& error) {
        if(error.code()!=std::errc::resource_unavailable_try_again &&
           error.code()!=std::errc::not_enough_memory) throw;
    } catch(const Error& error) {
        if(error.code()!=ExitCode::resource) throw;
    }
    return consumed;
}
}
