#include "spr_dtl_scores.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include <algorithm>
#include <chrono>
#include <stdexcept>

namespace aioi::detail {

SprDtlScores::SprDtlScores(const SprCandidates& source,InsideCacheLimits limits,double eta)
    : origin_(source),producer_(source),limits_(limits),eta_(eta),timing_(TimingSession::current()) {}

std::unique_ptr<SprDtlScores> SprDtlScores::make(const SprCandidates& source,const UndatedDtl& model,
                                                 unsigned workers,InsideCacheLimits limits,double eta) {
    if(workers<2 || eta<=0) return {};
    auto first=model.clone_for_parallel_spr();
    if(!first) return {};
    // A 249-state inside row takes about four times the space of a small row.
    // Keep a full cache per medium worker under the implicit memory policy.
    if(model.extinction().size()<63) limits.bytes/=workers;
    else if(workers>6) limits.bytes=limits.bytes*6/workers;
    auto scores=std::unique_ptr<SprDtlScores>(new SprDtlScores(source,limits,eta));
    scores->models_.push_back(std::move(first));
    for(unsigned i=1;i<workers;++i) scores->models_.push_back(model.clone_for_parallel_spr());
    scores->pending_.reserve(workers);
    if(scores->timing_) scores->metrics_.resize(workers);
    return scores;
}

SprDtlScores::Block SprDtlScores::score(SprCandidates& cursor,std::size_t count,std::size_t worker) {
    TimingSession local(timing_!=nullptr);
    InsideCacheBudget budget(limits_);
    SprScoringActivity::Scope scoring(&activity_);
    Block block;
    try {
        block.rows.reserve(count);
        for(std::size_t i=0;i<count && !cancelled_.load(std::memory_order_relaxed);++i) {
            if(!cursor.next()) throw std::logic_error("Incomplete parallel SPR cursor");
            block.rows.push_back({cursor.move(),models_[worker]->evaluate(cursor.view(),eta_)});
        }
    } catch(...) {
        block.error=std::current_exception();
    }
    if(timing_) metrics_[worker]=local.worker_metrics();
    return block;
}

void SprDtlScores::refill(std::size_t remaining) {
    // Keep ordered lookahead within the original six-lane window.
    const auto chunk_size=std::min<std::size_t>(1024,6144/models_.size());
    pending_.clear();
    next_worker_=0;
    for(std::size_t worker=0;worker<models_.size() && remaining;++worker) {
        if(CpuBudget::expired()) break;
        SprCandidates start(producer_);
        const auto limit=std::min(chunk_size,remaining);
        std::size_t count=0;
        while(count<limit && producer_.next()) ++count;
        if(!count) break;
        remaining-=count;
        pending_.push_back(std::async(std::launch::async,[this,worker,count,start=std::move(start)]() mutable {
            return score(start,count,worker);
        }));
    }
}

SprDtlScores::Block SprDtlScores::collect(std::size_t worker) {
    auto block=pending_[worker].get();
    if(timing_) timing_->merge_worker(metrics_[worker],workers_used());
    return block;
}

void SprDtlScores::discard_blocks() noexcept {
    cancelled_.store(true,std::memory_order_relaxed);
    for(std::size_t i=0;i<pending_.size();++i) if(pending_[i].valid()) {
        // Join workers before reusing their private model and timing slots.
        try {collect(i);} catch(...) {}
    }
    pending_.clear();
    current_={};
    next_worker_=next_row_=0;
}

SprDtlScores::~SprDtlScores() {discard_blocks();}

bool SprDtlScores::restore_producer() {
    // A worker or a partially launched refill may have advanced beyond the
    // last row delivered to the caller. Rebuild off to the side so a further
    // allocation failure during recovery leaves the retry position intact.
    SprCandidates restored(origin_);
    for(std::size_t i=0;i<published_;++i) {
        if(CpuBudget::expired()) return false;
        if(!restored.next()) throw std::logic_error("Missing published SPR placement during recovery");
    }
    for(auto& model:models_) model=model->clone_for_parallel_spr();
    producer_=std::move(restored);
    cancelled_.store(false,std::memory_order_relaxed);
    restore_required_=false;
    return true;
}

void SprDtlScores::prefetch(std::size_t remaining) {
    if(!remaining || restore_required_ || current_.error || next_row_!=current_.rows.size() ||
       next_worker_!=pending_.size() || CpuBudget::expired()) return;
    try {
        refill(remaining);
    } catch(...) {
        discard_blocks();
        restore_required_=true;
        throw;
    }
}

std::optional<ReconciliationScore> SprDtlScores::next(SprMove move,std::size_t remaining) {
    if(!remaining || CpuBudget::expired()) return {};
    if(next_row_==current_.rows.size()) {
        try {
            if(restore_required_ && !restore_producer()) return {};
            if(current_.error) std::rethrow_exception(current_.error);
            if(next_worker_==pending_.size()) refill(remaining);
            if(CpuBudget::expired()) return {};
            if(next_worker_==pending_.size()) throw std::logic_error("Missing requested parallel SPR placement");
            auto& task=pending_[next_worker_];
            if(task.wait_for(std::chrono::milliseconds(0))!=std::future_status::ready) {
                TimingScope wait(TimingPhase::spr_profile_wait);
                while(task.wait_for(std::chrono::milliseconds(2))!=std::future_status::ready) {
                    if(CpuBudget::expired()) return {};
                }
            }
            current_=collect(next_worker_++);
            next_row_=0;
            if(current_.rows.empty() && current_.error) std::rethrow_exception(current_.error);
        } catch(...) {
            discard_blocks();
            restore_required_=true;
            throw;
        }
    }
    const auto& row=current_.rows.at(next_row_);
    if(row.move.pruned!=move.pruned || row.move.target!=move.target)
        throw std::logic_error("Parallel SPR placement differs from search cursor");
    ++next_row_;
    ++published_;
    return row.score;
}
}
