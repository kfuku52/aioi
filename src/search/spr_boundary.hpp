#pragma once

#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/progress.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <exception>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <typeinfo>

namespace aioi::detail {

// large_broad_spr has already checked the LG exchangeabilities and four
// stored classes. Without parsed metadata a zero rate can also mean +R3+I,
// and four DNA states alone cannot distinguish GTR from HKY or JC.
inline bool large_spr_r4(const Substitution& live,const Model* spec,bool allow_gtr) {
    if(!live.free_rate || live.rates.size()!=4) return false;
    if(!spec) return live.states==20 && live.rates.front()>0.;
    return spec->asrv=="free-rate" && spec->categories==4 && !spec->invariant &&
        ((live.states==20 && spec->base=="LG") || (allow_gtr && live.states==4 && spec->base=="GTR"));
}

// Both unrestricted transfer streams already require the default inside cache.
// Biological extinction iterated from zero stays zero without loss.
inline bool can_screen_transfer(const UndatedDtl& model,const SearchOptions& options,double incumbent) {
    return std::isfinite(incumbent) && options.spr_scoring_workers==8 &&
        options.root_cache.bytes==RootCacheLimits{}.bytes &&
        options.root_cache.entries==RootCacheLimits{}.entries &&
        typeid(model)==typeid(UndatedDtl) && model.supports_positive_nni_workers() &&
        std::ranges::any_of(model.biological_extinction(),[](double e){return e>0.;});
}

// Keep fitted X1 replay on its original filter, even if the new incumbent is finite.
inline bool can_screen_x1(const UndatedDtl& model,const SearchOptions& options,
                          double incumbent,bool replay) {
    return !replay && can_screen_transfer(model,options,incumbent);
}

// The cached positive NNI scan already checks the inside cache and budgets.
// Reuse the X1 screen's backend, root cache, worker and first-pass guards.
inline bool can_share_profiled_nni(const UndatedDtl& dtl,const SearchOptions& options,
                                   const Model& spec,std::size_t taxa,double incumbent,bool replay) {
    return taxa>=8192 && taxa<=10'000 && options.root_search=="all" &&
        (spec.base=="GTR" || spec.base=="LG") && spec.asrv=="free-rate" &&
        spec.categories==4 && !spec.invariant &&
        dtl.extinction().size()>DtlGraftLikelihood::dense_max_states &&
        can_screen_x1(dtl,options,incumbent,replay);
}

// Ordered reconciliation lookahead for a single immutable, unrestricted R4
// scan. The caller alone advances the search cursor and charges evaluations.
// A replay starts a new instance with the current parameter generation.
class SprBoundary {
    static constexpr unsigned lanes=4;
    struct Row {SprMove move; ReconciliationScore score;};
    struct Lane {
        std::unique_ptr<UndatedDtl> model;
        std::size_t end=0,ready=0;
        bool done=false;
        std::exception_ptr error;
        std::optional<TimingSession::WorkerMetrics> metrics;
    };
public:
    static std::unique_ptr<SprBoundary> make(const UndatedDtl& model,const SearchOptions& options,
                                              double eta,std::size_t nodes,std::size_t remaining) {
        // supports_zero_transfer_root_workers requires the optimized triangular
        // solver and inside reuse. With T=0, biological extinction iterated
        // from zero stays identically zero at L=0, even with missing tips.
        if(options.spr_scoring_workers!=8 || eta!=0 || remaining<nodes || nodes<8191 ||
           options.inside_cache.bytes!=InsideCacheLimits{}.bytes ||
           options.inside_cache.entries!=InsideCacheLimits{}.entries ||
           options.root_cache.bytes!=RootCacheLimits{}.bytes ||
           options.root_cache.entries!=RootCacheLimits{}.entries ||
           CpuBudget::cpu_limited() || MemoryBudget::current() ||
           typeid(model)!=typeid(UndatedDtl) || !model.supports_zero_transfer_root_workers() ||
           !std::ranges::any_of(model.biological_extinction(),[](double e){return e>0.;}) ||
           CpuBudget::expired()) return {};
        try {
            return std::unique_ptr<SprBoundary>(new SprBoundary(model,nodes));
        } catch(const std::bad_alloc&) {return {};}
        catch(const std::system_error&) {return {};}
    }

    ~SprBoundary() {cancel();}
    SprScoringActivity& activity() noexcept {return activity_;}

    // Source is already positioned on the first requested proposal. Never
    // span a fitted ordinal, even when the next inherited cut is cached.
    bool prepare(const SprCandidates& source,std::size_t remaining) {
        if(disabled_ || !remaining || CpuBudget::expired()) return false;
        if(next_<rows_.size()) return true;
        if(remaining<minimum_) return false;
        try {
            rows_.resize(std::min<std::size_t>(320'000,remaining));
            current_=next_=ready_=0;
            const auto wall=CpuBudget::wall_remaining();
            const auto deadline=wall?std::optional(monotonic_seconds()+*wall):std::nullopt;
            pending_=lanes;
            for(unsigned i=0;i<lanes;++i) {
                if(CpuBudget::expired()) {cancel();return false;}
                auto& lane=workers_[i];
                const auto begin=i*rows_.size()/lanes;
                lane.ready=begin;
                lane.end=(i+1)*rows_.size()/lanes;
                lane.done=false;
                lane.error=nullptr;
                threads_.emplace_back([this,&lane,begin,deadline,cursor=SprCandidates(source)]
                                      (std::stop_token stop) mutable {
                    score(lane,cursor,begin,deadline,stop);
                });
            }
            return true;
        } catch(const std::bad_alloc&) {
        } catch(const std::system_error&) {
        }
        // No row has been consumed. Stop even a partially launched team
        // before the ordinary scorer takes over on the unchanged cursor.
        cancel();
        return false;
    }

    std::optional<ReconciliationScore> take(SprMove move) {
        if(disabled_ || CpuBudget::expired()) return {};
        if(next_>=rows_.size()) throw std::logic_error("Missing boundary SPR placement");
        if(next_==ready_) {
            if(next_==workers_[current_].end) ++current_;
            auto& lane=workers_[current_];
            auto lock=wait([&] {return lane.ready>next_ || lane.done;});
            if(CpuBudget::expired()) return {};
            if(next_==lane.ready) {
                if(lane.error) std::rethrow_exception(lane.error);
                // A worker's monotonic deadline can precede the owner's
                // next wall-clock tick. Resume serially at this very row.
                lock.unlock();
                cancel();
                return {};
            }
            ready_=lane.ready;
        }
        const auto& row=rows_[next_];
        if(row.move.pruned!=move.pruned || row.move.target!=move.target)
            throw std::logic_error("Boundary SPR cursor mismatch");
        // A fitted tree or a short serial tail can immediately follow.
        if(++next_==rows_.size()) join();
        return row.score;
    }

    // Ordinary sequence rechecks can use all eight workers themselves.
    void finish() {
        if(threads_.empty()) return;
        wait([&] {return pending_==0;});
        if(CpuBudget::expired()) cancel();
        else join();
    }

private:
    SprBoundary(const UndatedDtl& model,std::size_t minimum)
        : minimum_(minimum),timing_(TimingSession::current()) {
        threads_.reserve(lanes);
        // This factory clones the exact rates and immutable context. Its
        // optional positive-transfer cache tuning is inactive for T=0.
        for(auto& lane:workers_) lane.model=model.positive_nni_worker();
        activity_.sequence_limit=[this] {
            progress_poll();
            if(pending_!=0) return 8-lanes;
            join();
            return 8u;
        };
    }

    void score(Lane& lane,SprCandidates& cursor,std::size_t begin,
               std::optional<double> deadline,std::stop_token stop) {
        TimingSession local(timing_!=nullptr);
        auto next=begin;
        auto stopped=[&] {return stop.stop_requested() || (deadline && monotonic_seconds()>=*deadline);};
        try {
            SprScoringActivity::Scope busy(&activity_);
            InsideCacheLimits limits;
            limits.bytes/=lanes;
            InsideCacheBudget cache(limits);
            for(auto skip=begin;skip && !stopped();) {
                const auto count=std::min<std::size_t>(1024,skip);
                if(cursor.skip_deferred(count)!=count) throw std::logic_error("Short boundary SPR seek");
                skip-=count;
            }
            while(next<lane.end && !stopped()) {
                if(next!=begin && !cursor.next()) throw std::logic_error("Short boundary SPR range");
                rows_[next]={cursor.move(),lane.model->evaluate(cursor.view(),0.)};
                ++next;
                if((next-begin)%64==0) {
                    {std::lock_guard lock(mutex_);lane.ready=next;}
                    changed_.notify_one();
                }
            }
        } catch(...) {lane.error=std::current_exception();}
        if(timing_) {
            lane.metrics=local.worker_metrics();
            // Account for time spent seeking and copying proposals, but only
            // the canonical search cursor generates new candidates.
            lane.metrics->counters[static_cast<std::size_t>(TimingCounter::spr_candidates)]=0;
        }
        {
            std::lock_guard lock(mutex_);
            lane.ready=next;
            lane.done=true;
            --pending_;
        }
        changed_.notify_one();
    }

    template<class Ready>
    std::unique_lock<std::mutex> wait(Ready ready) {
        std::unique_lock lock(mutex_);
        if(ready()) return lock;
        TimingScope waiting(TimingPhase::spr_profile_wait);
        while(!ready() && !CpuBudget::expired()) {
            changed_.wait_for(lock,std::chrono::milliseconds(2));
            progress_poll();
        }
        return lock;
    }

    void join() {
        if(threads_.empty()) return;
        for(auto& thread:threads_) thread.join();
        threads_.clear();
        if(timing_) for(auto& lane:workers_) if(lane.metrics) {
            timing_->merge_worker(*lane.metrics,activity_.peak());
            lane.metrics.reset();
        }
    }
    void cancel() {
        for(auto& thread:threads_) thread.request_stop();
        join();
        disabled_=true;
        pending_=0;
    }

    const std::size_t minimum_;
    TimingSession* const timing_;
    SprScoringActivity activity_;
    std::array<Lane,lanes> workers_;
    std::vector<Row> rows_;
    std::size_t current_=0,next_=0,ready_=0;
    bool disabled_=false;
    std::mutex mutex_;
    std::condition_variable changed_;
    std::atomic_uint pending_=0;
    std::vector<std::jthread> threads_;
};
}
