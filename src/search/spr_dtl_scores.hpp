#pragma once

#include "aioi/search.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/timing.hpp"
#include <atomic>
#include <exception>
#include <future>
#include <memory>
#include <vector>

namespace aioi::detail {

// Independent cursors score contiguous parts of one unfiltered neighborhood.
// The consumer sees every placement, including a failure, in traversal order.
class SprDtlScores {
public:
    static std::unique_ptr<SprDtlScores> make(const SprCandidates&,const UndatedDtl&,unsigned workers,
                                              InsideCacheLimits,double eta);
    ~SprDtlScores();
    void prefetch(std::size_t remaining);
    std::optional<ReconciliationScore> next(SprMove,std::size_t remaining);
    unsigned workers_used() const noexcept {return activity_.peak();}
    SprScoringActivity& activity() noexcept {return activity_;}

private:
    struct Row {SprMove move;ReconciliationScore score;};
    struct Block {std::vector<Row> rows;std::exception_ptr error;};
    SprDtlScores(const SprCandidates&,InsideCacheLimits,double);
    void refill(std::size_t remaining);
    Block score(SprCandidates&,std::size_t count,std::size_t worker);
    Block collect(std::size_t worker);
    void discard_blocks() noexcept;
    bool restore_producer();

    const SprCandidates origin_;
    SprCandidates producer_;
    InsideCacheLimits limits_;
    double eta_;
    TimingSession* timing_;
    std::vector<std::unique_ptr<UndatedDtl>> models_;
    std::vector<TimingSession::WorkerMetrics> metrics_;
    std::atomic_bool cancelled_{false};
    SprScoringActivity activity_;
    std::vector<std::future<Block>> pending_;
    Block current_;
    std::size_t next_worker_=0,next_row_=0,published_=0;
    bool restore_required_=false;
};
}
