#include <cstdlib>
#include <map>
#include "aioi/version.hpp"
#include "aioi/detail/branch_trials.hpp"
#include "aioi/detail/restart.hpp"
#include "aioi/detail/root_eta_screen.hpp"
#include "aioi/detail/root_eta_plan.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/transfer_handoff.hpp"
#include "aioi/search.hpp"
#include "aioi/detail/mad_rooting.hpp"
#include "aioi/timing.hpp"
#include "aioi/progress.hpp"
#include "aioi/local_msc.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/optimize.hpp"
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/detail/tip_spr.hpp"
#include "aioi/detail/zero_length_spr.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/empirical_aa.hpp"
#include "spr_dtl_scores.hpp"
#include "spr_boundary.hpp"
#include "spr_clade.hpp"
#include "clade_hierarchy.hpp"
#include "native_lg_conflicts.hpp"
#include "parallel_rescue.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <exception>
#include <functional>
#include <future>
#include <mutex>
#include <system_error>
#include <thread>
#include <cmath>
#include <set>
#include <sstream>
#include <iomanip>
#include <queue>
#include <cfenv>
#include <numeric>
#include <variant>
#include <ranges>
#include <typeinfo>

namespace aioi {
double eta_regularization(double eta,double linear,double precision,double center) {
    return -linear*eta-precision*(eta-center)*(eta-center);
}
JointScore score_tree(const Tree& tree,SequenceLikelihood& sequence,const ReconciliationBackend* dtl,double eta,double penalty,double precision,double center) {
    JointScore score;score.sequence=sequence.evaluate(tree);
    if(dtl) {const auto r=dtl->evaluate(tree,eta);score.reconciliation=r.log_likelihood;score.ascertainment_correction=r.log_ascertainment_correction;}
    score.parameter_prior=eta_regularization(eta,penalty,precision,center);
    score.update_objective();return score;
}

namespace {
// The ML caller supplies the parsed model. Four stored categories alone
// cannot distinguish GTR+R4 from a mixture with an invariant category.
bool medium_x1_dna(const SearchModel& model,const SearchOptions& options,std::size_t taxa) {
    if(taxa>600 || !options.spr_batching || !model.free_rate_line ||
       !(model.eta>0.) || model.eta_penalty!=0. || model.eta_precision!=0. ||
       options.inside_cache.bytes!=InsideCacheLimits{}.bytes ||
       options.inside_cache.entries!=InsideCacheLimits{}.entries ||
       options.root_cache.bytes!=RootCacheLimits{}.bytes ||
       options.root_cache.entries!=RootCacheLimits{}.entries) return false;
    const auto& spec=model.free_rate_line->model;
    if(spec.base!="GTR" || spec.asrv!="free-rate" || spec.categories!=4 || spec.invariant) return false;
    const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
    // The small dense graft scorer also solves triangular systems. Nonfinite
    // grafts leave the sequence floor open and get ordinary reconciliation.
    // Biological extinction stays zero without loss even with incomplete detection.
    return dtl && typeid(*dtl)==typeid(UndatedDtl) && dtl->extinction().size()==2*24-1 &&
        (detail::SprDtlNeighborhood::supports(*dtl) ||
         detail::DtlGraftLikelihood::supports_zero_transfer_screen(*dtl)) &&
        std::ranges::any_of(dtl->biological_extinction(),[](double e){return e>0.;});
}

// X1 already has each graft's reconciliation score. The sequence bound
// needs the R4 and positive-edge checks of SprClade and the normalized
// mixture of enable_high_rate_guard. Identity components can be adjacent
// when every move touching one is left open.
bool guarded_zero_dna(const Tree& tree,const Substitution& model) {
    if(tree.unrooted || std::fegetround()!=FE_TONEAREST) return false;
    volatile double tiny=std::numeric_limits<double>::denorm_min();
    const auto probability=[](double x){return x>=1.e-5 && x<=1.;};
    const auto unit=[](double x){return std::abs(x-1.)<=1.e-10;};
    if(!(tiny+tiny>tiny) || !std::ranges::all_of(model.weights,probability) ||
       !std::ranges::all_of(model.frequencies,probability) ||
       !std::ranges::all_of(model.rates,[](double r){return r>=1.e-4 && std::isfinite(r);}) ||
       !std::ranges::all_of(model.q,[](double q){return std::abs(q)>=1.e-8 && std::abs(q)<=100.;}) ||
       !unit(std::accumulate(model.frequencies.begin(),model.frequencies.end(),0.)) ||
       !unit(std::accumulate(model.weights.begin(),model.weights.end(),0.)) ||
       !unit(std::inner_product(model.weights.begin(),model.weights.end(),model.rates.begin(),0.)))
        return false;
    const double slowest=std::ranges::min(model.rates);
    for(const auto& node:tree.nodes) if(node.parent && node.length!=0.) {
        const double length=node.length.value_or(.1);
        if(!(length<=10. && .5*length*slowest>=1.e-10)) return false;
    }
    return true;
}

// Candidate scores are computed one move at a time on the same tree. Two
// five-node neighborhoods with no common node can be edited in either order.
std::vector<NniMove> disjoint_nnis(const Tree& tree,std::vector<std::pair<double,NniMove>>& improving) {
    std::stable_sort(improving.begin(),improving.end(),[](const auto& a,const auto& b) {
        return a.first>b.first;
    });
    std::vector<bool> used(tree.nodes.size());
    std::vector<NniMove> moves;
    for(const auto& proposal:improving) {
        const auto move=proposal.second;
        const auto& child=tree.nodes[move.child];
        const auto parent=*child.parent;
        const auto& siblings=tree.nodes[parent].children;
        const auto sibling=siblings[siblings[0]==move.child?1:0];
        const std::array<NodeId,5> nodes{move.child,parent,child.children[0],child.children[1],sibling};
        if(std::any_of(nodes.begin(),nodes.end(),[&](NodeId id){return used[id];})) continue;
        for(auto id:nodes) used[id]=true;
        moves.push_back(move);
    }
    return moves;
}
// Each lane owns its cursor and mutable reconciliation cache. The
// consumer retains the original candidate order and rechecks contenders.
class PositiveNniScores {
    struct Lane {
        std::size_t end=0,ready=0;
        bool finished=false;
        std::exception_ptr error;
        std::optional<TimingSession::WorkerMetrics> metrics;
    };
public:
    PositiveNniScores(const Tree& tree,const NniCandidates& source,const UndatedDtl& model,
                      double eta,std::size_t count,unsigned workers) :
        timing_(TimingSession::current()),scores_(count),lanes_(workers) {
        const auto remaining=detail::CpuBudget::wall_remaining();
        const auto deadline=remaining?std::optional(detail::monotonic_seconds()+*remaining):std::nullopt;
        threads_.reserve(workers);
        auto producer=source;
        for(unsigned index=0;index<workers;++index) {
            const auto begin=index*count/workers,end=(index+1)*count/workers;
            auto cursor=producer;
            for(auto i=begin;i<end;++i)
                if(!producer.next()) throw std::logic_error("Incomplete ordered NNI range");
            auto& lane=lanes_[index];
            lane.end=end;
            lane.ready=begin;
            threads_.emplace_back([this,&tree,&model,&lane,begin,eta,deadline,cursor=std::move(cursor)]
                                  (std::stop_token stop) mutable {
                std::size_t next=begin;
                TimingSession timing(timing_!=nullptr);
                std::exception_ptr error;
                try {
                    const auto remaining=deadline?std::optional(*deadline-detail::monotonic_seconds()):std::nullopt;
                    if((!remaining || *remaining>0.) && !stop.stop_requested()) {
                        const detail::CpuBudget timer(std::nullopt,detail::process_cpu_seconds,remaining);
                        InsideCacheBudget cache(InsideCacheLimits{});
                        TimingScope phase(TimingPhase::dtl_nni_scoring);
                        auto backend=model.positive_nni_worker();
                        if(!stop.stop_requested() && !detail::CpuBudget::expired())
                            (void)backend->evaluate(tree,eta);
                        while(next<lane.end && !stop.stop_requested() && !detail::CpuBudget::expired()) {
                            if(!cursor.next()) throw std::logic_error("Incomplete parallel NNI range");
                            scores_[next++]=backend->evaluate(cursor.view(),eta);
                            if(next==begin+1 || (next-begin)%8==0) {
                                {std::lock_guard lock(mutex_);lane.ready=next;}
                                ready_.notify_one();
                            }
                        }
                    }
                } catch(...) {error=std::current_exception();}
                {
                    std::lock_guard lock(mutex_);
                    lane.ready=next;
                    lane.error=std::move(error);
                    lane.finished=true;
                    if(timing_) lane.metrics=timing.worker_metrics();
                }
                ready_.notify_one();
            });
        }
    }
    ~PositiveNniScores() {
        for(auto& worker:threads_) worker.request_stop();
        threads_.clear();
        if(timing_) for(const auto& lane:lanes_)
            if(lane.metrics) timing_->merge_worker(*lane.metrics,static_cast<unsigned>(lanes_.size()));
    }
    std::optional<ReconciliationScore> take(std::size_t ordinal) {
        while(ordinal>=lanes_.at(current_).end) ++current_;
        auto& lane=lanes_[current_];
        std::unique_lock lock(mutex_);
        while(ordinal>=lane.ready && !lane.finished) {
            if(detail::CpuBudget::expired()) return {};
            ready_.wait_for(lock,std::chrono::milliseconds(15));
            lock.unlock();
            progress_poll();
            lock.lock();
        }
        if(ordinal<lane.ready) return scores_[ordinal];
        if(lane.error) std::rethrow_exception(lane.error);
        return {};
    }
private:
    TimingSession* timing_;
    std::vector<ReconciliationScore> scores_;
    std::vector<Lane> lanes_;
    std::size_t current_=0;
    std::mutex mutex_;
    std::condition_variable ready_;
    std::vector<std::jthread> threads_;
};

// Fixed starts recur at adjacent roots and can reuse each worker's
// reconciliation cache. The optimizer consumes them in the original order.
class EtaSeedWorkers {
public:
    EtaSeedWorkers(const ReconciliationBackend* backend,const Tree& tree,const SearchOptions& options) :
        root_limits_(options.root_cache), inside_limits_(options.inside_cache) {
        if(options.spr_scoring_workers<4 || options.mad_rooting || MemoryBudget::current() ||
           tree.nodes.size()<999 || tree.nodes.size()>1997 || inside_limits_.entries<4096 ||
           inside_limits_.bytes<64*1024*1024) return;
        const auto* dtl=dynamic_cast<const UndatedDtl*>(backend);
        if(!dtl || root_limits_.entries<RootCacheLimits{}.entries ||
           root_limits_.bytes<RootCacheLimits{}.bytes) return;
        try {
            for(auto& worker:workers_) {
                worker=dtl->root_eta_worker();
                if(!worker) return;
                worker->enter_root_scan(tree);
            }
        } catch(const std::bad_alloc&) {
            workers_={};
        } catch(const Error& error) {
            if(error.code()!=ExitCode::resource) throw;
            workers_={};
        }
    }

    template<class Input>
    void start(const Input& tree,double current,std::size_t remaining) {
        if(!workers_.back() || remaining<6) return;
        unsigned active=1;
        try {
            for(std::size_t i=0;i<workers_.size();++i) {
                const double value=starts_[i];
                if(value==current) continue;
                pending_[i]=std::async(std::launch::async,[this,i,&tree,value] {
                    RootCacheBudget root_budget(workers_[i].get(),{root_limits_.bytes/4,root_limits_.entries/4});
                    InsideCacheBudget inside_budget({inside_limits_.bytes/4,inside_limits_.entries/4});
                    return workers_[i]->evaluate(tree,value);
                });
                ++active;
            }
        } catch(const std::system_error&) {
            disable();
        } catch(const std::bad_alloc&) {
            disable();
        }
        workers_used_=std::max(workers_used_,active);
        if(auto* timing=TimingSession::current()) timing->note_concurrency(active);
    }

    unsigned workers_used() const {return workers_used_;}

    std::optional<ReconciliationScore> take(double eta) {
        for(std::size_t i=0;i<starts_.size();++i) {
            if(eta!=starts_[i] || !pending_[i].valid()) continue;
            try {
                return pending_[i].get();
            } catch(const std::bad_alloc&) {
                disable();
            } catch(const Error& error) {
                if(error.code()!=ExitCode::resource) throw;
                disable();
            }
        }
        return std::nullopt;
    }

    // Futures must finish before the root cursor is edited or destroyed.
    void finish() noexcept {
        for(auto& future:pending_) if(future.valid()) future.wait();
        for(auto& future:pending_) future={};
    }

private:
    void disable() noexcept {
        finish();
        workers_={};
    }

    static constexpr std::array<double,3> starts_{.2,.5,1.};
    RootCacheLimits root_limits_;
    InsideCacheLimits inside_limits_;
    std::array<std::unique_ptr<UndatedDtl>,3> workers_;
    std::array<std::future<ReconciliationScore>,3> pending_;
    unsigned workers_used_=1;
};

// All columns belong to this root pass and this rate generation. A seed
// appears once even when the current eta or the hint is also a fixed start.
using RootEtaSeeds=detail::RootEtaScreen::Seeds;
using RootEtaRefinement=detail::RootEtaScreen::Refinement;

template<class Input,class Plan=detail::RootEtaPlan>
RootEtaProfile profile_root_eta_impl(const Input& tree,const ReconciliationBackend& dtl,const JointScore& baseline,
    double eta,double penalty,std::size_t& evaluations,std::size_t budget,
    double precision,double center,std::optional<double> hint,EtaSeedWorkers* workers=nullptr,
    const std::atomic_bool* cancelled=nullptr,const RootEtaSeeds* samples=nullptr,
    std::size_t ordinal=0,Plan* plan=nullptr,const RootEtaRefinement* refinement=nullptr) {
    TimingScope timing(TimingPhase::root_eta_profile);
    struct Join {EtaSeedWorkers* workers; ~Join() {if(workers) workers->finish();}} join{workers};
    if(workers && evaluations<budget && !detail::CpuBudget::expired())
        workers->start(tree,eta,budget-evaluations);
    RootEtaProfile best;best.eta=eta;best.score=baseline;
    best.score.reconciliation=best.score.objective=-std::numeric_limits<double>::infinity();
    auto trial=[&](double value,double& objective) {
        if(evaluations>=budget || detail::CpuBudget::expired() ||
           (cancelled && cancelled->load(std::memory_order_relaxed))) {best.complete=false;return false;}
        ++evaluations;++best.evaluations;progress_poll();
        auto s=baseline;
        const auto cached=samples ? std::ranges::find(*samples,value,&RootEtaSeeds::value_type::first)
                                  : RootEtaSeeds::const_iterator{};
        if(samples && cached!=samples->end()) {
            // The ascertainment correction depends on the rate generation only.
            s.reconciliation=cached->second[ordinal];
        } else if(const auto shared=refinement?refinement->lookup(ordinal,value):std::nullopt) {
            s.reconciliation=*shared;
        } else {
            const auto seed=workers?workers->take(value):std::nullopt;
            const auto r=seed?*seed:plan?plan->score(value):dtl.evaluate(tree,value);
            s.reconciliation=r.log_likelihood;s.ascertainment_correction=r.log_ascertainment_correction;
        }
        s.parameter_prior=eta_regularization(value,penalty,precision,center);s.update_objective();
        objective=s.objective;
        if(s.objective>best.score.objective) {best.score=s;best.eta=value;}
        return true;
    };
    double value=0;if(!trial(eta,value)) return best;
    for(double start:{0.,.2,.5,1.}) if(start!=eta&&!trial(start,value)) return best;
    if(hint&&*hint!=eta&&*hint!=0&&*hint!=.2&&*hint!=.5&&*hint!=1&&!trial(*hint,value)) return best;
    if(std::isfinite(best.score.objective)) {
        const auto fit=maximize_bounded(0,1,best.eta,best.score.objective,trial,
            detail::RootEtaScreen::brent_tolerance,detail::RootEtaScreen::brent_steps);
        best.complete=fit.complete;
    }
    return best;
}

// A whole profile uses only the fixed rate generation and the trial tree.
// Publish results through the original single cursor and keep its ordering,
// tie policy and evaluation limit. Each mutable backend belongs to one lane.
class RootProfileWorkers {
    // Five seeds, one hint, two endpoints and at most 24 Brent steps.
    static constexpr std::size_t max_trials=8+detail::RootEtaScreen::brent_steps;
    static constexpr std::size_t lookahead_batches=2;
    static constexpr std::size_t roots_per_group=2;
    static constexpr auto large_knot_count=detail::RootEtaScreen::large_knot_count;
    static constexpr std::array small_knots{.01,.05,.2,.35,.5,.75,.90,.97,.99};

    struct Completed {
        RootEtaProfile profile;
        std::unique_ptr<TimingSession::WorkerMetrics> timing;
        std::exception_ptr error;
    };
    struct Lane {
        std::unique_ptr<UndatedDtl> backend;
        RootCandidates cursor;
        RootInsideReuse reuse;
        std::size_t next=0;
        std::array<std::optional<Completed>,lookahead_batches*roots_per_group> ready;
        std::future<void> worker;
        Lane(std::unique_ptr<UndatedDtl> source,const Tree& tree) :
            backend(std::move(source)),cursor(tree),
            reuse(backend.get(),tree,0.,RootInsideReuse::EtaProfile::active_incumbent) {}
    };

public:
    RootProfileWorkers(const SearchModel& model,const SearchOptions& options,
                       const Tree& tree,std::optional<std::size_t> count) :
        model_(model),options_(options),root_limits_(options.root_cache),inside_limits_(options.inside_cache),
        count_(count.value_or(0)) {
        // Even below 250 tips, profiling every root can dominate an ML run.
        // Require a full group per lane at the maximum supported width.
        const bool large=tree.nodes.size()>=16383 && tree.nodes.size()<=32767 &&
            options.spr_scoring_workers==8 && !detail::CpuBudget::cpu_limited();
        if(!options.parallel_root_profiles || options.spr_scoring_workers<4 ||
           !model.profile_root_eta || options.mad_rooting || tree.unrooted ||
           (!large && tree.nodes.size()>1997) || count_<64*roots_per_group ||
           root_limits_.bytes!=RootCacheLimits{}.bytes || root_limits_.entries!=RootCacheLimits{}.entries ||
           inside_limits_.bytes!=InsideCacheLimits{}.bytes || inside_limits_.entries!=InsideCacheLimits{}.entries ||
           MemoryBudget::current()) return;
        const auto* backend=dynamic_cast<const UndatedDtl*>(model.reconciliation);
        if(!backend || backend->extinction().size()<31) return;
        zero_transfer_=large && backend->supports_zero_transfer_root_workers();
        if(large ? !zero_transfer_ && !backend->supports_positive_nni_workers()
                 : backend->extinction().size()>511) return;
        try {
            std::size_t cap=64;
            if(backend->extinction().size()<63) {
                // When the contraction guard precludes screening, every full
                // scan still has to profile all roots in the original order.
                cap=count_>=512 && backend->linear_solver_statistics().contraction_bound>=.8 ? 8 : 4;
            }
            const auto width=std::min<std::size_t>({options.spr_scoring_workers,cap,count_});
            // Keep consecutive roots together on the large species backend.
            large_=large;
            group_=(width>8 || (large && !zero_transfer_))?roots_per_group:1;
            if(width>8 && std::getenv("AIOI_DYNAMIC_ROOTS"))
                ordered_.resize(width*group_*lookahead_batches);
            if(width>8) {
                // Keep the total cache allowance within that of eight existing lanes.
                root_limits_.bytes=root_limits_.bytes*8/width;
                inside_limits_.bytes=inside_limits_.bytes*8/width;
            }
            for(std::size_t i=0;i<width;++i) {
                if(detail::CpuBudget::expired()) {lanes_.clear();return;}
                auto clone=large ? backend->positive_nni_worker() : backend->root_profile_worker();
                if(!clone) {lanes_.clear();return;}
                lanes_.push_back(std::make_unique<Lane>(std::move(clone),tree));
            }
        } catch(const std::bad_alloc&) {
            lanes_.clear();
        } catch(const Error& error) {
            if(error.code()!=ExitCode::resource) throw;
            lanes_.clear();
        }
    }
    ~RootProfileWorkers() {reset();}

    std::optional<RootEtaProfile> take(const JointScore& baseline,std::size_t remaining) {
        if(lanes_.empty() || ordinal_+skipped_>=count_) return std::nullopt;
        if(detail::CpuBudget::expired()) {cancel();return std::nullopt;}
        auto* timing=TimingSession::current();

        const auto knots=large_?large_knot_count:small_knots.size();
        if(!zero_transfer_ && ordinal_+skipped_==0 && remaining/(max_trials+knots)>=count_ &&
           !detail::CpuBudget::cpu_limited() &&
           detail::CpuBudget::wall_remaining().value_or(900.)>=(large_?900.:15.)) {
            if(large_) prepare_screen(baseline,detail::RootEtaScreen::large_grid());
            else prepare_screen(baseline,small_knots);
            if(detail::CpuBudget::expired()) return std::nullopt;
        }
        if(zero_transfer_ && ordinal_+skipped_==0 && remaining/max_trials>=count_) {
            prepare_lossless_screen();
            if(detail::CpuBudget::expired()) return std::nullopt;
        }
        if(compact_tasks() && screened_[ordinal_+skipped_]) {
            ++skipped_;
            RootEtaProfile omitted{baseline,model_.eta,true,screen_charge()+seeds_.size()+zero_trials_};
            if(zero_trials_) omitted.score.reconciliation=-std::numeric_limits<double>::infinity();
            omitted.score.objective=-std::numeric_limits<double>::infinity();
            return omitted;
        }
        const auto width=zero_trials_?std::min(lanes_.size(),task_count()):lanes_.size();
        const auto batch_width=width*group_;
        const auto batch=ordinal_/batch_width;
        auto& lane=*lanes_[(ordinal_/group_)%width];
        auto& ready=result_slot(lane,ordinal_,batch_width);
        {
            std::lock_guard lock(mutex_);
            const auto batch_end=std::min(task_count(),(batch+1)*batch_width);
            const auto lookahead_end=std::min(task_count(),(batch+lookahead_batches)*batch_width);
            const auto funded=remaining/(max_trials+screen_charge());
            if(group_>1 && funded>0) {
                admitted_=std::max(admitted_,ordinal_+std::min(funded,lookahead_end-ordinal_));
            } else if(lookahead_end-ordinal_<=funded) {
                admitted_=std::max(admitted_,lookahead_end);
            } else if(batch_end-ordinal_<=funded) {
                admitted_=std::max(admitted_,batch_end);
            } else if(ordinal_==admitted_) {
                // A short tail uses the ordinary scorer at the original batch boundary.
                return std::nullopt;
            }
        }
        if(workers_used_==1) {
            try {
                for(std::size_t i=caller_lane_?1:0;i<width;++i) {
                    auto& owned_lane=*lanes_[i];
                    owned_lane.worker=std::async(std::launch::async,[this,&owned_lane,baseline,i,width,
                            eta=model_.eta,penalty=model_.eta_penalty,precision=model_.eta_precision,
                            center=model_.eta_center,hint=model_.eta_hint,profile_timing=timing!=nullptr] {
                        run_lane(owned_lane,i,width,baseline,eta,penalty,precision,center,hint,profile_timing);
                    });
                }
            } catch(const std::bad_alloc&) {
                reset();return std::nullopt;
            } catch(const std::system_error&) {
                reset();return std::nullopt;
            }
            workers_used_=static_cast<unsigned>(std::min(width,count_));
            if(timing) timing->note_concurrency(workers_used_);
        }
        changed_.notify_all();
        // Keep the ordered consumer inside the same eight-lane allocation.
        // Its own timing session already covers this step.
        if(caller_lane_ && &lane==lanes_.front().get())
            run_lane(lane,0,width,baseline,model_.eta,model_.eta_penalty,model_.eta_precision,
                     model_.eta_center,model_.eta_hint,false,ordinal_);

        std::unique_lock lock(mutex_);
        std::optional<TimingScope> wait;
        if(!ready) wait.emplace(TimingPhase::root_profile_wait);
        while(!ready) {
            if(changed_.wait_for(lock,std::chrono::milliseconds(5),[&] {return ready.has_value();})) break;
            lock.unlock();
            if(detail::CpuBudget::expired()) {cancel();return std::nullopt;}
            progress_poll();
            lock.lock();
        }
        wait.reset();
        auto completed=std::move(*ready);
        ready.reset();
        lock.unlock();
        changed_.notify_all();

        // Even a ready result is speculative until the ordered consumer
        // reaches it. A deadline never publishes a later root.
        if(detail::CpuBudget::expired()) {cancel();return std::nullopt;}
        try {
            if(completed.error) std::rethrow_exception(completed.error);
            ++ordinal_;
            if(timing && completed.timing) timing->merge_worker(*completed.timing,workers_used_);
            return completed.profile;
        } catch(const std::bad_alloc&) {
            reset();
        } catch(const Error& error) {
            if(error.code()!=ExitCode::resource) throw;
            reset();
        }
        return std::nullopt;
    }

    bool enabled() const {return !lanes_.empty();}
    unsigned workers_used() const {return seeds_.empty()?workers_used_:8;}

private:
    bool compact_tasks() const noexcept {return zero_trials_ || !seeds_.empty();}
    std::size_t task_count() const noexcept {return compact_tasks()?survivors_.size():count_;}
    std::size_t screen_charge() const noexcept {
        return screened_.empty() || zero_trials_ ? 0 : (large_?large_knot_count:small_knots.size());
    }

    // At T=L=0 with complete detection each feasible clade has one
    // possible species. At eta=1/2 both the direct and all X1 histories
    // have positive mixture weight. Absent support there is therefore
    // absent at every eta, including both endpoints. Reuse consecutive
    // root edits for this test only. Survivors keep the full scalar fit.
    void prepare_lossless_screen() {
        TimingScope timing(TimingPhase::root_eta_bound);
        try {
            RootCandidates roots(lanes_.front()->cursor.tree());
            detail::LosslessSprScore support(*lanes_.front()->backend,.5);
            std::vector<unsigned char> empty;
            std::vector<std::size_t> survivors;
            empty.reserve(count_);
            while(roots.next()) {
                if(detail::CpuBudget::expired()) return;
                const auto feasible=support.has_support(roots.view());
                if(!feasible) return;
                if(*feasible) survivors.push_back(empty.size());
                empty.push_back(!*feasible);
            }
            if(empty.size()!=count_ || survivors.size()==count_) return;
            // Infeasible roots run only the distinct starts, never Brent.
            const std::array starts{model_.eta,0.,.2,.5,1.,model_.eta_hint.value_or(0.)};
            for(auto it=starts.begin();it!=starts.end();++it)
                if(std::find(starts.begin(),it,*it)==it) ++zero_trials_;
            screened_=std::move(empty);
            survivors_=std::move(survivors);
            timing_count(TimingCounter::root_eta_bound_scores,count_);
            timing_count(TimingCounter::root_eta_bound_pruned,count_-survivors_.size());
        } catch(const std::bad_alloc&) {
            // The ordinary ordered workers remain available.
        }
    }

    template<std::size_t N>
    void prepare_screen(const JointScore& feasible,const std::array<double,N>& eta_knots) {
        const auto* dtl=dynamic_cast<const UndatedDtl*>(model_.reconciliation);
        if(!dtl || dtl->extinction().size()<31 ||
           !(dtl->linear_solver_statistics().contraction_bound<.8) ||
           !std::isfinite(feasible.objective) || std::fegetround()!=FE_TONEAREST) return;
        TimingScope timing(TimingPhase::root_eta_bound);
        const auto& tree=lanes_.front()->cursor.tree();
        try {
            const RootCandidates directions(tree);
            const auto& graph=directions.adjacency();
            std::size_t cherries=0;
            for(const auto& adjacent:graph) if(adjacent.size()==3) {
                const auto leaves=std::count_if(adjacent.begin(),adjacent.end(),
                    [&](const auto& a) {return graph[a.first].size()==1;});
                if(leaves==2) ++cherries;
            }
            // A canonical history can use one mixture at every noncherry
            // interior vertex. A rotation drops the mixture of its child,
            // and placing the root on a pendant edge can break one cherry.
            const auto tips=tree.leaf_labels().size();
            const auto degree=static_cast<long double>(tree.nodes.size()-tips-(cherries?cherries-1:0));
            if(degree<=0) return;
            const auto sample=[&](std::size_t lane,double eta,detail::RootEtaScreen::Mask mask,unsigned workers) {
                auto& backend=*lanes_[lane]->backend;
                if(!large_) return backend.root_eta_bound_samples(directions,eta);
                return detail::RootEtaScreen::sample(backend,directions,eta,mask,workers);
            };
            auto screen=detail::RootEtaScreen::compute(model_,feasible,count_,degree,eta_knots,lanes_.size(),sample);
            if(!screen) return;
            const auto pruned=static_cast<std::size_t>(std::ranges::count(screen->omitted,1));
            // Distribute only surviving ordinals. Widely separated groups
            // of competitive roots can then run together in the same batch.
            if(large_) {
                survivors_.reserve(count_-pruned);
                for(std::size_t i=0;i<count_;++i) if(!screen->omitted[i]) survivors_.push_back(i);
                // This fully funded scan has the same R4, positive transfer
                // and loss requirements as the profiled NNI scorer.
                if(!model_.local_msc && model_.free_rate_line &&
                   detail::can_share_profiled_nni(*dtl,options_,model_.free_rate_line->model,tips,
                                                  feasible.objective,false))
                    refinements_=screen->sample_brent(model_,feasible,survivors_,lanes_.size(),sample);
            }
            screened_=std::move(screen->omitted);
            seeds_=std::move(screen->seeds);
            caller_lane_=screen->shared_refinement || !refinements_.empty();
            // With fewer than two survivors per lane, start independent
            // fits immediately. Keep paired cursor locality for long scans.
            if(large_ && survivors_.size()<lanes_.size()*roots_per_group) group_=1;
            timing_count(TimingCounter::root_eta_bound_pruned,pruned);
        } catch(const std::bad_alloc&) {
            screened_.clear();
        } catch(const std::system_error&) {
            screened_.clear();
        } catch(const Error& error) {
            if(error.code()!=ExitCode::resource && error.code()!=ExitCode::numerical) throw;
            screened_.clear();
        }
    }

    std::size_t slot(std::size_t ordinal,std::size_t batch_width) const noexcept {
        return (ordinal/batch_width)%lookahead_batches*group_+ordinal%group_;
    }

    std::optional<Completed>& result_slot(Lane& lane,std::size_t ordinal,std::size_t batch_width) {
        return ordered_.empty() ? lane.ready[slot(ordinal,batch_width)] : ordered_[ordinal%ordered_.size()];
    }

    void run_lane(Lane& lane,std::size_t first,std::size_t width,const JointScore& baseline,
                  double eta,double penalty,double precision,double center,
                  std::optional<double> hint,bool profile_timing,std::optional<std::size_t> single={}) {
        const auto batch_width=width*group_;
        std::size_t dynamic_end=0;
        std::size_t dynamic_next=0;
        for(std::size_t i=0;;++i) {
            std::size_t target;
            {
                std::unique_lock lock(mutex_);
                if(single) target=*single;
                else if(ordered_.empty()) {
                    target=(i/group_)*batch_width+first*group_+i%group_;
                    if(target>=task_count()) break;
                    changed_.wait(lock,[&] {
                        return cancelled_.load(std::memory_order_relaxed) ||
                            (target<admitted_ && !result_slot(lane,target,batch_width));
                    });
                } else {
                    if(dynamic_next==dynamic_end) {
                        changed_.wait(lock,[&] {
                            return cancelled_.load(std::memory_order_relaxed) || next_group_==count_ ||
                                next_group_<admitted_;
                        });
                        if(cancelled_.load(std::memory_order_relaxed) || next_group_==count_) return;
                        dynamic_next=next_group_;
                        dynamic_end=std::min(admitted_,next_group_+group_);
                        next_group_=dynamic_end;
                    }
                    target=dynamic_next++;
                }
                if(cancelled_.load(std::memory_order_relaxed)) return;
            }
            auto& ready=result_slot(lane,target,batch_width);

            Completed completed;
            try {
                TimingSession local_timing(profile_timing);
                RootCacheBudget root_budget(lane.backend.get(),root_limits_);
                InsideCacheBudget inside_budget(inside_limits_);
                const auto root=compact_tasks()?survivors_[target]:target;
                while(lane.next<=root) {
                    if(cancelled_.load(std::memory_order_relaxed)) return;
                    if(!lane.cursor.next()) throw std::logic_error("Root profile cursor exhausted");
                    ++lane.next;
                }
                if(!screened_.empty() && screened_[root]) {
                    completed.profile={baseline,eta,true,screen_charge()};
                    completed.profile.score.objective=-std::numeric_limits<double>::infinity();
                } else {
                    std::size_t evaluations=0;
                    auto plan=zero_transfer_ && !zero_trials_ ?
                        detail::RootEtaPlan::make(*lane.backend,lane.cursor) : nullptr;
                    completed.profile=profile_root_eta_impl(lane.cursor.view(),*lane.backend,baseline,eta,
                        penalty,evaluations,max_trials,precision,center,hint,nullptr,&cancelled_,
                        seeds_.empty()?nullptr:&seeds_,root,plan.get(),
                        refinements_.empty()?nullptr:&refinements_[target]);
                    completed.profile.evaluations+=screen_charge();
                }
                if(profile_timing)
                    completed.timing=std::make_unique<TimingSession::WorkerMetrics>(local_timing.worker_metrics());
            } catch(...) {
                completed.error=std::current_exception();
            }
            const bool failed=static_cast<bool>(completed.error);
            {
                std::lock_guard lock(mutex_);
                ready.emplace(std::move(completed));
            }
            changed_.notify_all();
            if(failed || single) return;
        }
    }

    void cancel() noexcept {
        {
            std::lock_guard lock(mutex_);
            cancelled_.store(true,std::memory_order_relaxed);
        }
        changed_.notify_all();
    }
    void reset() noexcept {
        cancel();
        for(auto& lane:lanes_) if(lane->worker.valid()) lane->worker.wait();
        lanes_.clear();
    }
    const SearchModel& model_;
    const SearchOptions& options_;
    bool large_=false,zero_transfer_=false,caller_lane_=false;
    RootEtaSeeds seeds_;
    std::vector<RootEtaRefinement> refinements_;
    std::size_t skipped_=0,zero_trials_=0;
    std::vector<std::size_t> survivors_;
    std::vector<unsigned char> screened_;
    RootCacheLimits root_limits_;
    InsideCacheLimits inside_limits_;
    std::size_t count_;
    std::size_t group_=1;
    std::size_t ordinal_=0;
    std::size_t admitted_=0;
    unsigned workers_used_=1;
    std::mutex mutex_;
    std::condition_variable changed_;
    std::atomic_bool cancelled_=false;
    std::vector<std::unique_ptr<Lane>> lanes_;
    std::vector<std::optional<Completed>> ordered_;
    std::size_t next_group_=0;
};
 }
RootEtaProfile detail::profile_handoff_eta(const Tree& tree,const ReconciliationBackend& dtl,
    const JointScore& score,double penalty,std::size_t& evaluations,std::size_t budget,
    double precision,double center,std::optional<double> hint,unsigned workers,unsigned& used) {
    TransferHandoff plan(tree,dtl,workers,used);
    return profile_root_eta_impl(tree,dtl,score,0.,penalty,evaluations,budget,precision,center,hint,
                                 nullptr,nullptr,nullptr,0,&plan);
}
detail::RateRefinement detail::refine_handoff_rates(const Tree& tree,JointScore& score,SearchModel& model,
        DtlParameters& rates,std::unique_ptr<ReconciliationBackend>& owner,std::size_t& evaluations,
        std::size_t budget,unsigned workers) {
    RateRefinement fit;
    const auto remaining=CpuBudget::global_wall_remaining();
    if(!remaining || *remaining<30. || CpuBudget::expired() || evaluations>=budget ||
       budget-evaluations<2 || !owner || model.reconciliation!=owner.get() ||
       !(rates.transfer>0 && model.eta>0 && model.eta<1) || !std::isfinite(score.objective)) return fit;
    TimingScope timing(TimingPhase::dtl_parameter_fit);
    // Poll between charged points. Reserve most of the tail for ordinary
    // main search, including when one trial runs longer than expected.
    const double reserve=*remaining-std::min(12.,.15 * *remaining);
    using Point=std::array<double,4>;
    Point best{rates.duplication,rates.transfer,rates.loss,model.eta};
    double best_value=score.objective;
    auto process=[](const Point& x) {return DtlParameters{x[0],x[1],x[2]};};
    {
        TransferHandoff::RateTrials plan(tree,*owner,workers,fit.workers);
        if(!plan.enabled()) return fit;
        auto trial=[&](const Point& x,double& value) {
            if(CpuBudget::expired()) {fit.stop=CpuBudget::stop_reason();return false;}
            if(evaluations>=budget-1) {fit.stop="trial-limit";return false;}
            if(*CpuBudget::global_wall_remaining()<=reserve) {fit.stop="main-reserve";return false;}
            ++evaluations;
            ++fit.trials;
            progress_poll();
            try {
                const auto r=plan.score(process(x),x[3]);
                if(!r) {fit.stop="workspace-unavailable";return false;}
                auto s=score;
                s.reconciliation=r->log_likelihood;
                s.ascertainment_correction=r->log_ascertainment_correction;
                s.parameter_prior=eta_regularization(x[3],model.eta_penalty,model.eta_precision,model.eta_center);
                s.update_objective();
                value=s.objective;
            } catch(const Error& error) {
                if(error.code()!=ExitCode::input) throw;
                value=-std::numeric_limits<double>::infinity();
            }
            if(value>best_value+1e-8) {best=x;best_value=value;}
            return true;
        };
        // Two probes and at most one safeguarded quadratic proposal per
        // coordinate. Revisit transfer and loss after the eta update.
        constexpr Point relative{.01,.25,.05,.125};
        for(unsigned axis:{1u,0u,2u,3u,1u,2u}) {
            const auto center=best;
            const double f=best_value;
            const double upper=axis==3?1.:20.;
            const double h=std::min(relative[axis]*center[axis],(upper-center[axis])*.5);
            if(!(h>0.)) continue;
            auto point=center;
            double left,right;
            point[axis]-=h;
            if(!trial(point,left)) break;
            point[axis]=center[axis]+h;
            if(!trial(point,right)) break;
            const double curvature=(f-left)+(f-right);
            if(!std::isfinite(curvature) || curvature<=0.) continue;
            const double step=std::clamp(.5*(right-left)/curvature,-2.,2.);
            point[axis]=std::clamp(center[axis]+h*step,0.,upper);
            double value;
            if(point!=center && point!=best && !trial(point,value)) break;
        }
    }
    if(fit.stop.empty()) fit.stop="sweep-complete";
    if(CpuBudget::expired()) {fit.stop=CpuBudget::stop_reason();return fit;}
    if(!(best_value>score.objective+1e-8)) return fit;
    if(*CpuBudget::global_wall_remaining()<.8 * *remaining) {fit.stop="main-reserve";return fit;}
    // The graph has been released. Check once with a cold scalar backend
    // and the committed sequence state before publishing any part of a fit.
    ++evaluations;
    ++fit.checks;
    progress_poll();
    std::unique_ptr<ReconciliationBackend> next;
    JointScore verified;
    try {
        next=owner->clone_parameters(process(best));
        verified=score_tree(tree,model.sequence,next.get(),best[3],model.eta_penalty,
                            model.eta_precision,model.eta_center);
    } catch(const std::bad_alloc&) {
        fit.stop="verification-unavailable";
        return fit;
    }
    if(!std::isfinite(verified.objective) || std::abs(verified.objective-best_value)>1e-7)
        throw Error(ExitCode::numerical,"DTLX rate refinement failed score verification");
    if(verified.objective>score.objective+1e-8) {
        owner=std::move(next);
        model.reconciliation=owner.get();
        rates=process(best);
        model.eta=best[3];
        score=verified;
        fit.accepted=true;
    }
    return fit;
}
RootEtaProfile profile_root_eta(const Tree& tree,const ReconciliationBackend& dtl,const JointScore& score,double eta,double penalty,std::size_t& evaluations,std::size_t budget,double precision,double center,std::optional<double> hint) {
    return profile_root_eta_impl(tree,dtl,score,eta,penalty,evaluations,budget,precision,center,hint);
}
RootEtaProfile profile_root_eta(const CandidateTreeView& tree,const ReconciliationBackend& dtl,const JointScore& score,double eta,double penalty,std::size_t& evaluations,std::size_t budget,double precision,double center,std::optional<double> hint) {
    return profile_root_eta_impl(tree,dtl,score,eta,penalty,evaluations,budget,precision,center,hint);
}
std::vector<Tree> nni_neighbors(const Tree& tree) {
    TimingScope timing(TimingPhase::nni_generation);
    std::vector<Tree> result;std::set<std::string> keys;
    for(auto child:postorder(tree)) {
        const auto& node=tree.nodes[child];if(node.leaf()||!node.parent) continue;
        const auto parent=*node.parent;
        if(node.children.size()!=2||tree.nodes[parent].children.size()!=2) unsupported("NNI requires a rooted binary tree");
        const auto sibling=tree.nodes[parent].children[tree.nodes[parent].children[0]==child?1:0];
        for(unsigned which=0;which<2;++which) {
            Tree candidate=tree;const auto exchanged=node.children[which];
            candidate.nodes[child].children[which]=sibling;
            for(auto& pchild:candidate.nodes[parent].children) if(pchild==sibling) pchild=exchanged;
            candidate.nodes[sibling].parent=child;candidate.nodes[exchanged].parent=parent;
            const auto key=canonical_newick(candidate,false);
            if(keys.insert(key).second) result.push_back(std::move(candidate));
        }
    }
    timing_count(TimingCounter::nni_candidates,result.size());return result;
}
std::vector<Tree> spr_neighbors(const Tree& tree,std::size_t radius) {
    TimingScope timing(TimingPhase::spr_generation);
    std::vector<Tree> result;std::set<std::string> keys{canonical_newick(tree,false)};
    const auto order=postorder(tree);
    for(auto u:order) {
        if(u==tree.root) continue;
        const auto p=*tree.nodes[u].parent;
        // The root is preserved by SPR. Relocating it is a separate operation.
        if(p==tree.root) continue;
        const auto g=*tree.nodes[p].parent;
        const auto v=tree.nodes[p].children[tree.nodes[p].children[0]==u?1:0];
        std::set<NodeId> pruned;std::vector<NodeId> stack{u};
        while(!stack.empty()) {auto id=stack.back();stack.pop_back();pruned.insert(id);for(auto c:tree.nodes[id].children) stack.push_back(c);}
        std::vector<std::size_t> distance(tree.nodes.size(),tree.nodes.size());distance[p]=0;std::queue<NodeId> pending;pending.push(p);
        while(!pending.empty()) {const auto id=pending.front();pending.pop();auto adjacent=tree.nodes[id].children;if(tree.nodes[id].parent) adjacent.push_back(*tree.nodes[id].parent);for(auto j:adjacent) if(distance[j]==tree.nodes.size()) {distance[j]=distance[id]+1;pending.push(j);}}
        for(auto w:order) {
            if(w==tree.root||w==p||pruned.contains(w)||(radius&&distance[w]>radius)) continue;
            Tree t=tree;
            for(auto& c:t.nodes[g].children) if(c==p) c=v;
            t.nodes[v].parent=g;t.nodes[v].length=t.nodes[v].length.value_or(.1)+t.nodes[p].length.value_or(.1);
            const auto parent=*t.nodes[w].parent;
            for(auto& c:t.nodes[parent].children) if(c==w) c=p;
            const double length=t.nodes[w].length.value_or(.1);
            t.nodes[p].parent=parent;t.nodes[p].length=length*.5;t.nodes[p].children={u,w};
            t.nodes[u].parent=p;t.nodes[w].parent=p;t.nodes[w].length=length*.5;
            const auto key=canonical_newick(t,false);
            if(keys.insert(key).second) result.push_back(std::move(t));
        }
    }
    timing_count(TimingCounter::spr_candidates,result.size());return result;
}
std::vector<Tree> root_candidates(const Tree& tree) {
    TimingScope timing(TimingPhase::root_generation);
    if(tree.nodes[tree.root].leaf()) return {tree};
    using Edge=std::pair<NodeId,double>;
    std::vector<std::vector<Edge>> adjacent(tree.nodes.size());
    for(auto id:postorder(tree)) if(tree.nodes[id].parent) {
        const auto p=*tree.nodes[id].parent;const double length=tree.nodes[id].length.value_or(.1);
        adjacent[id].emplace_back(p,length);adjacent[p].emplace_back(id,length);
    }
    Tree source=tree;NodeId root=tree.root;
    if(tree.nodes[root].children.size()==2) {
        const auto a=tree.nodes[root].children[0],b=tree.nodes[root].children[1];
        const double length=tree.nodes[a].length.value_or(.1)+tree.nodes[b].length.value_or(.1);
        auto remove=[&](NodeId x) {auto& edges=adjacent[x];edges.erase(std::remove_if(edges.begin(),edges.end(),[&](const auto& e) {return e.first==root;}),edges.end());};
        remove(a);remove(b);adjacent[root].clear();adjacent[a].emplace_back(b,length);adjacent[b].emplace_back(a,length);
    } else if(tree.unrooted&&tree.nodes[root].children.size()==3) {root=source.nodes.size();source.nodes.emplace_back();adjacent.emplace_back();}
    else unsupported("Root search requires a binary rooted or unrooted tree");
    std::vector<Tree> result;std::set<std::string> keys;
    for(NodeId a=0;a<adjacent.size();++a) for(const auto& [b,length]:adjacent[a]) if(a<b) {
        Tree t=source;t.root=root;t.unrooted=false;
        for(auto& node:t.nodes) {node.children.clear();node.parent.reset();node.length.reset();}
        t.nodes[root].label.clear();t.nodes[root].children={a,b};
        auto orient=[&](auto&& self,NodeId id,NodeId previous,NodeId parent,double edge_length)->void {
            t.nodes[id].parent=parent;t.nodes[id].length=edge_length;
            for(const auto& [next,d]:adjacent[id]) if(next!=previous) {t.nodes[id].children.push_back(next);self(self,next,id,id,d);}
        };
        orient(orient,a,b,root,length*.5);orient(orient,b,a,root,length*.5);
        const auto key=canonical_newick(t,false);if(keys.insert(key).second) result.push_back(std::move(t));
    }
    timing_count(TimingCounter::root_candidates,result.size());return result;
}
SearchResult search_nni(Tree tree,SequenceLikelihood& seq,const ReconciliationBackend* dtl,double eta,SearchOptions options) {
    SearchModel model{seq,dtl,eta,{},{}};
    return search_joint(std::move(tree),model,options);
}
SearchResult search_joint(Tree tree,SearchModel& model,SearchOptions options) {
    InsideCacheBudget inside_budget(options.inside_cache);
    TimingScope timing(TimingPhase::search);
    auto& seq=model.sequence;
    if(!options.max_evaluations||!options.max_rounds) invalid("Search budgets must be positive");
    if(options.topology_moves!="nni"&&options.topology_moves!="spr") unsupported("Topology moves must be nni or spr");
    if(options.root_search!="fixed"&&options.root_search!="all"&&options.root_search!="adaptive") unsupported("Root search must be fixed, all or adaptive");
    if(options.mad_rooting&&!model.reconciliation) unsupported("MAD rooting requires a reconciliation model");
    if(tree.unrooted) {
        if(options.root_search=="fixed") unsupported("A fixed root requires a rooted input tree");
        RootCandidates roots(tree);if(!roots.next()) invalid("No root candidates");tree=roots.tree();
    }
    SearchResult result;result.tree=std::move(tree);
    result.score=score_tree(result.tree,seq,model.reconciliation,model.eta,model.eta_penalty,
                            model.eta_precision,model.eta_center);
    if(options.mad_rooting) detail::apply_mad_root_weight(result.score,result.tree);
    result.starting_objective=result.score.objective;
    const auto hard_ceiling=options.max_evaluations;
    auto evaluation_limit_reason=[&] {
        if(detail::CpuBudget::expired()) return detail::CpuBudget::stop_reason();
        return options.max_evaluations<hard_ceiling?"automatic-round-allowance":"max-evaluations";
    };
    result.evaluations=1;result.evaluation_allowance=hard_ceiling;
    ProgressSearch progress(result,model.reconciliation?(model.eta_penalty||model.eta_precision||options.mad_rooting?"penalized_joint_tree":"joint_tree_ml"):"sequence_ml");
    auto trace=[&](const std::string& action,std::size_t batch_size=0) {std::ostringstream out;out<<std::setprecision(17)<<"{\"schema_version\":\"0.1.0\",\"software_version\":" << json_string(software_version) << ",\"model_id\":\"search-cached-verified\",\"action\":"<<json_string(action)<<",\"evaluation\":"<<result.evaluations<<",\"objective\":";if(std::isfinite(result.score.objective)) out<<result.score.objective;else out<<"null";if(batch_size) out<<(action=="spr-batch"?",\"spr_count\":":",\"nni_count\":")<<batch_size;out<<"}";result.trace.push_back(out.str());progress_mark(action);};
    trace("initial");
    auto stop_time=[](SearchResult& charges) {
        if(!detail::CpuBudget::expired()) return false;
        charges.budget_exhausted=true;charges.stop_reason=detail::CpuBudget::stop_reason();
        return true;
    };
    auto stop_cpu=[&] {return stop_time(result);};
    if(stop_cpu()) return result;
    auto can_evaluate=[&evaluation_limit_reason](SearchResult& charges,std::size_t limit) {
        if(charges.evaluations<limit && !detail::CpuBudget::expired()) return true;
        charges.budget_exhausted=true;charges.stop_reason=evaluation_limit_reason();
        return false;
    };
    // The reconciliation, eta prior and ascertainment belong to this exact
    // candidate. Only the sequence term and any MAD weight change on an edge.
    auto verify_branches=[&options,&can_evaluate](SequenceLikelihood& workspace,SearchResult& charges,
            std::size_t limit,const Tree& candidate,JointScore& score,const JointScore& baseline) {
        if(!can_evaluate(charges,limit)) return false;
        score=baseline;
        score.sequence=workspace.evaluate(candidate);
        if(options.mad_rooting) detail::apply_mad_root_weight(score,candidate);
        else score.update_objective();
        ++charges.evaluations;progress_poll();return true;
    };
    auto evaluate=[&](const Tree& candidate,JointScore& score,const CandidateTreeView* view=nullptr,const double* sequence_score=nullptr,const ReconciliationScore* reconciled=nullptr) {
        if(!can_evaluate(result,options.max_evaluations)) return false;
        if(view) {
            score.sequence=sequence_score?*sequence_score:seq.evaluate(*view);
            if(model.reconciliation) {const auto r=reconciled?*reconciled:model.reconciliation->evaluate(*view,model.eta);
                score.reconciliation=r.log_likelihood;score.ascertainment_correction=r.log_ascertainment_correction;}
            score.parameter_prior=eta_regularization(model.eta,model.eta_penalty,model.eta_precision,model.eta_center);
        } else score=score_tree(candidate,seq,model.reconciliation,model.eta,model.eta_penalty,model.eta_precision,model.eta_center);
        if(options.mad_rooting) detail::apply_mad_root_weight(score,candidate);
        else if(view) score.update_objective();
        ++result.evaluations;progress_poll();return true;
    };
    auto optimize_impl=[&options,&can_evaluate,&verify_branches,&stop_time](
            SequenceLikelihood& workspace,SearchResult& charges,std::size_t limit,
            Tree& current,JointScore& current_score,const std::vector<NodeId>& ids,unsigned passes) {
        TimingScope timing(TimingPhase::branch_optimization);
        ProgressPhase progress_phase("branch_optimization");
        if(stop_time(charges)) return false;
        auto branch_scope=workspace.branch_scope(current);
        EdgeLikelihood profile;
        std::vector<double> trial_scratch;
        const bool pack_trials=!options.mad_rooting && workspace.pack_branch_trials();
        const bool reuse_endpoints=MemoryBudget::current()==nullptr;
        std::optional<detail::MadBranchTrials> mad_trials;
        if(options.mad_rooting) mad_trials.emplace(current);
        std::optional<std::size_t> coordinates;
        if(ProgressWork::enabled())
            coordinates=ids.size()-static_cast<std::size_t>(std::count(ids.begin(),ids.end(),current.root));
        for(unsigned pass=0;pass<passes;++pass) {
            ProgressWork work("branch",coordinates);
            const double before=current_score.objective;
            for(auto id:ids) {
                if(stop_time(charges)) return false;
                if(id==current.root) continue;
                const double original=current.nodes[id].length.value_or(.1);
                workspace.prepare_edge_likelihood(current,id,profile);
                const detail::BranchTrials trials(profile,pack_trials?&trial_scratch:nullptr);
                double best_length=original,best_objective=current_score.objective;
                auto trial=[&](double length,double& objective,const double* cached=nullptr) {
                    if(length==original) {objective=current_score.objective;return true;}
                    // Reserve one full BEAGLE verification for the best proposal.
                    if(!can_evaluate(charges,limit-1)) return false;
                    if(cached) objective=*cached;
                    else {
                        objective=trials.evaluate(length)+current_score.reconciliation+current_score.parameter_prior;
                        if(mad_trials) {
                            TimingScope mad_timing(TimingPhase::mad_branch_trial);
                            objective+=mad_trials->log_weight(current,id,length);
                        }
                    }
                    ++charges.evaluations;progress_poll();
                    if(objective>best_objective+1e-8) {best_length=length;best_objective=objective;}
                    return true;
                };
                bool complete=true,stationary=false;double lower=0,upper=10,x=original;
                // Analytic spectral derivatives accelerate branch trials. A
                // bracketed step and the original Brent path guard zero mass,
                // nonconcave mixtures and failed Newton proposals.
                // The unweighted search uses spectral derivatives alone.
                if(!options.mad_rooting) {
                    TimingScope newton_timing(TimingPhase::branch_newton);
                    for(unsigned iteration=0;iteration<12;++iteration) {
                        if(!can_evaluate(charges,limit-1)) {complete=false;break;}
                        const auto d=trials.derivatives(x);++charges.evaluations;progress_poll();
                        const double objective=d[0]+current_score.reconciliation+current_score.parameter_prior;
                        if(objective>best_objective+1e-8) {best_length=x;best_objective=objective;}
                        if(!std::isfinite(d[1])||!std::isfinite(d[2])) {if(x==0) {x=1e-5;continue;}break;}
                        if(std::abs(d[1])<1e-5&&d[2]<0) {stationary=true;break;}
                        if(d[1]>0) lower=x;else upper=x;
                        if((x==0&&d[1]<0)||(x==10&&d[1]>0)) {stationary=true;break;}
                        double next=d[2]<0?x-d[1]/d[2]:(lower+upper)*.5;
                        if(!(next>lower&&next<upper)) next=(lower+upper)*.5;
                        if(std::abs(next-x)<1e-7*(1+x)) break;x=next;
                    }
                }
                // Check both exact boundaries even after local convergence.
                // Neither Newton nor Brent certifies a global mixture maximum.
                double at_lower=0,at_upper=0;
                if(complete) {
                    TimingScope endpoint_timing(TimingPhase::branch_endpoint_checks);
                    if(!trial(0,at_lower)||!trial(10,at_upper)) complete=false;
                }
                if(complete&&mad_trials&&options.mad_branch_newton&&original<=10) {
                    TimingScope newton_timing(TimingPhase::branch_newton);
                    const double brent_start=best_length, brent_score=best_objective;
                    // At zero, coincident tip pairs can disappear from the MAD
                    // sum. Use derivatives inside the interval and score the
                    // actual endpoints through the ordinary objective.
                    constexpr double lo=1e-6, hi=10-lo;
                    x=std::clamp(original,lo,hi);
                    for(unsigned iteration=0;iteration<8;++iteration) {
                        if(charges.evaluations>=limit-1 || detail::CpuBudget::expired()) break;
                        std::optional<std::array<double,2>> mad;
                        {
                            TimingScope timing_mad(TimingPhase::mad_branch_derivatives);
                            mad=mad_trials->derivatives(current,id,x);
                        }
                        if(!mad) break;
                        const auto d=trials.derivatives(x);
                        ++charges.evaluations;progress_poll();
                        timing_count(TimingCounter::mad_newton_iterations);
                        const double slope=d[1]+(*mad)[0], curvature=d[2]+(*mad)[1];
                        if(!std::isfinite(slope)||!std::isfinite(curvature)||curvature>=0) break;
                        const double step=-slope/curvature;
                        if((x==lo&&slope<=0)||(x==hi&&slope>=0)||std::abs(step)<=1e-7*(1+x)) {
                            double score=0;
                            const double candidate=x==lo&&slope<=0 ? 0 : x==hi&&slope>=0 ? 10 : x;
                            const double* cached=reuse_endpoints&&candidate==0 ? &at_lower
                                : reuse_endpoints&&candidate==10 ? &at_upper : nullptr;
                            if(!trial(candidate,score,cached)) {complete=false;break;}
                            if(!std::isfinite(score)||score<brent_score-1e-8) break;
                            // The first interior probe that Brent would take
                            // can reject a stationary point in a worse basin.
                            constexpr double golden=.3819660112501051;
                            const double guard=brent_start+golden*(brent_start<5?10-brent_start:-brent_start);
                            const double proposed=best_objective;
                            if(!trial(guard,score)) {complete=false;break;}
                            stationary=score<=proposed+1e-8;
                            if(stationary) timing_count(TimingCounter::mad_newton_coordinates);
                            break;
                        }
                        if(slope>0) lower=x;
                        else upper=x;
                        const double next=std::clamp(x+step,lo,hi);
                        if(!(next>lower&&next<upper)) break;
                        x=next;
                    }
                    if(!stationary) {best_length=brent_start;best_objective=brent_score;}
                }
                if(complete&&!stationary) {
                    TimingScope brent_timing(TimingPhase::branch_brent);
                    auto brent_trial=[&](double length,double& objective) {
                        if(length!=0&&length!=10) return trial(length,objective);
                        TimingScope endpoint_timing(TimingPhase::branch_brent_endpoint);
                        // The coordinate has not moved since these probes. Keep the
                        // logical trial and its budget check, and preserve the normal
                        // likelihood path when RSS polling is active.
                        const double* cached=reuse_endpoints?(length==0?&at_lower:&at_upper):nullptr;
                        return trial(length,objective,cached);
                    };
                    const auto maximum=maximize_bounded(0,10,best_length,best_objective,brent_trial,1e-7,options.branch_iterations);
                    complete=maximum.complete;
                    if(options.mad_rooting) timing_count(TimingCounter::mad_brent_interior_trials,
                                                        maximum.trials-std::min<std::size_t>(2,maximum.trials));
                }
                if(best_length!=original) {
                    TimingScope verification_timing(TimingPhase::branch_coordinate_verify);
                    workspace.set_branch_length(current,id,best_length);JointScore verified;
                    if(!verify_branches(workspace,charges,limit,current,verified,current_score)) {workspace.set_branch_length(current,id,original);return false;}
                    if(std::isfinite(verified.objective)&&std::abs(verified.objective-best_objective)>1e-7) throw Error(ExitCode::numerical,"Edge likelihood failed full BEAGLE verification");
                    if(verified.objective>current_score.objective+1e-8) {current_score=verified;++charges.branch_updates;}
                    else workspace.set_branch_length(current,id,original);
                }
                if(!complete) return false;
                work.advance();
            }
            if(!(current_score.objective>before+1e-7)) break;
        }
        return true;
    };
    auto optimize=[&](Tree& current,JointScore& score,const std::vector<NodeId>& ids,unsigned passes) {
        return optimize_impl(seq,result,options.max_evaluations,current,score,ids,passes);
    };
    auto all_branches=[&](unsigned passes) {
        if(!options.optimize_branches) return true;
        const bool complete=optimize(result.tree,result.score,postorder(result.tree),passes);trace("branches");return complete;
    };
    auto evaluate_line=[&](const Tree& t,JointScore& s) {
        return verify_branches(seq,result,options.max_evaluations,t,s,result.score);
    };
    auto accept_line=[&]{trace("line-lengths-rates");};
    auto fit=[&]() {
        ProgressPhase progress_phase("parameter_fitting");
        if(!model.fit_parameters) return true;
        if(!model.fit_parameters(result.tree,result.score,result.evaluations,options.max_evaluations)) {
            result.budget_exhausted=true;result.stop_reason=evaluation_limit_reason();trace("parameters-budget");return false;
        }
        trace("parameters");
        // Only joint refits offer this step, before their branch sweeps.
        if(options.freerate_scale_step && model.free_rate_line && options.optimize_branches &&
           !options.mad_rooting && !model.local_msc && !detail::CpuBudget::cpu_limited() &&
           result.evaluations<options.max_evaluations)
            return !stop_cpu() && model.free_rate_line->scale(seq,result,evaluate_line,accept_line);
        return true;
    };
    if(model.fit_initial_substitution) {
        const double previous=result.score.objective;
        if(!model.fit_initial_substitution(result.tree,result.score,result.evaluations,options.max_evaluations)) {
            result.budget_exhausted=true;result.stop_reason=evaluation_limit_reason();return result;
        }
        if(result.score.objective>previous) trace(model.compare_model_starts?"initial-model-screen":"initial-GTR-parameters");
    }
    const bool fit_free_rate=model.fit_sequence_parameters&&seq.uses_free_rate();
    const bool expand_on_stall=options.spr_expand_on_stall&&options.stream_spr&&fit_free_rate&&
        options.optimize_branches&&options.topology_moves=="spr"&&options.spr_radius==0&&
        !options.mad_rooting&&!model.local_msc;
    const bool adaptive=options.spr_adaptive_fitting&&expand_on_stall;
    if(!all_branches(adaptive?1:2)) return result;
    if(model.probe_distant_tips && options.optimize_branches && options.topology_moves=="spr" &&
       options.spr_radius==0 && result.evaluations<options.max_evaluations && !MemoryBudget::current()) {
        ProgressPhase phase("tip_spr_probe");
        const auto proposals=detail::propose_tip_spr(result.tree,seq.compressed_patterns());
        for(const auto& proposal:proposals) {
            const auto [tip,target]=proposal.move;
            const auto parent=result.tree.nodes[tip].parent;
            if(parent==result.tree.root || parent==result.tree.nodes[target].parent) continue;
            Tree candidate=result.tree;
            apply_spr(candidate,proposal.move);
            candidate.nodes[tip].length=proposal.stem_length;
            JointScore score;
            if(!evaluate(candidate,score)) return result;
            ++result.topology_candidates;
            if(score.objective>result.score.objective+1e-8) {
                result.tree=std::move(candidate);
                result.score=score;
                ++result.accepted_moves;
                ++result.spr_moves;
                trace("spr");
            }
        }
        for(unsigned pass=0;pass<2;++pass) {
            if(stop_cpu()) return result;
            if(result.evaluations>=options.max_evaluations) break;
            const auto clades=detail::propose_clade_spr(result.tree,seq.compressed_patterns());
            std::optional<Tree> best;
            JointScore best_score=result.score;
            for(const auto& proposal:clades) {
                Tree candidate=result.tree;
                apply_spr(candidate,proposal.move);
                candidate.nodes[proposal.move.pruned].length=proposal.stem_length;
                JointScore score;
                if(!evaluate(candidate,score)) break;
                ++result.topology_candidates;
                if(score.objective>best_score.objective+1e-8) {
                    best=std::move(candidate);
                    best_score=score;
                }
            }
            if(best) {
                result.tree=std::move(*best);
                result.score=best_score;
                ++result.accepted_moves;
                ++result.spr_moves;
                trace("spr");
            }
            if(result.budget_exhausted || stop_cpu()) return result;
            if(!best) break;
        }
        if(stop_cpu()) return result;
    }
    if(model.fit_sequence_parameters) {
        ProgressPhase progress_phase("sequence_parameter_fitting");
        if(!model.fit_sequence_parameters(result.tree,result.score,result.evaluations,options.max_evaluations)) {result.budget_exhausted=true;result.stop_reason=evaluation_limit_reason();return result;}
        trace("initial-DNA-parameters");if(!all_branches(adaptive?1:2)) return result;
    }
    // On a poor starting tree, estimating a rate as exactly zero can lock out
    // useful topology changes. First optimize the supplied positive-rate model,
    // then alternate ML parameter and tree updates under the same likelihood.
    bool parameters_active=!model.fit_parameters;
    const bool can_refit=model.fit_parameters||options.optimize_branches;
    const bool batch_fixed=options.allow_fixed_nni_batching && !can_refit && options.nni_batching && seq.uses_free_rate() &&
        options.stream_nni && !options.nni_prefit && !options.mad_rooting && !model.local_msc &&
        (options.topology_moves=="spr" || options.topology_moves=="nni");
    const double free_rate_round_tolerance=adaptive?.03:.001;
    struct Candidate {
        JointScore score;
        double eta;
        const char* action;
        std::variant<NniMove,SprMove,std::unique_ptr<Tree>> source;
    };
    struct Incumbent {Tree tree;JointScore score;std::string action;double eta;std::size_t group_size=0;};
    auto root_weights=[&](const Tree& t) {
        std::optional<detail::MadRootWeights> weights;
        if(options.mad_rooting) weights.emplace(t);
        return weights;
    };
    auto root_score=[&](const Tree& t,JointScore& score,double& eta,bool profile,
                        const std::optional<detail::MadRootWeights>& weights,const CandidateTreeView* view=nullptr,
                        EtaSeedWorkers* workers=nullptr,RootProfileWorkers* profiles=nullptr) {
        TimingScope timing(TimingPhase::root_scoring);
        if(weights) score.log_mad_root_weight=weights->log_weight(t);
        if(model.reconciliation&&profile&&model.profile_root_eta) {
            auto batch=profiles?profiles->take(score,options.max_evaluations-result.evaluations):std::nullopt;
            const auto fitted=batch ? *batch : view ?
                profile_root_eta_impl(*view,*model.reconciliation,score,eta,model.eta_penalty,result.evaluations,
                    options.max_evaluations,model.eta_precision,model.eta_center,model.eta_hint,workers) :
                profile_root_eta_impl(t,*model.reconciliation,score,eta,model.eta_penalty,result.evaluations,
                    options.max_evaluations,model.eta_precision,model.eta_center,model.eta_hint,workers);
            score=fitted.score;eta=fitted.eta;result.root_eta_evaluations+=fitted.evaluations;
            if(batch) {
                result.evaluations+=fitted.evaluations;
                if(!fitted.evaluations) score.objective=-std::numeric_limits<double>::infinity();
                result.root_eta_workers_used=std::max(result.root_eta_workers_used,profiles->workers_used());
            } else if(workers) result.root_eta_workers_used=std::max(result.root_eta_workers_used,workers->workers_used());
            if(!fitted.complete) {result.budget_exhausted=true;result.stop_reason=evaluation_limit_reason();return false;}
        } else {
            if(result.evaluations>=options.max_evaluations || detail::CpuBudget::expired()) {result.budget_exhausted=true;result.stop_reason=evaluation_limit_reason();return false;}
            if(model.reconciliation) {
                const auto r=view?model.reconciliation->evaluate(*view,eta):model.reconciliation->evaluate(t,eta);score.reconciliation=r.log_likelihood;score.ascertainment_correction=r.log_ascertainment_correction;
                score.parameter_prior=eta_regularization(eta,model.eta_penalty,model.eta_precision,model.eta_center);score.update_objective();
            }
            ++result.evaluations;progress_poll();
        }
        return true;
    };
    const bool parallel_root_eta=model.profile_root_eta && fit_free_rate &&
        seq.current_substitution().states==4 && seq.current_substitution().rates.size()==4;
    const bool batch_lg_roots=options.spr_scoring_workers>=4 &&
        seq.current_substitution().states==20 && seq.current_substitution().rates.size()==4 &&
        std::ranges::equal(seq.current_substitution().empirical_exchangeabilities,detail::lg_exchangeabilities);
    auto root_table=[&](const RootCandidates& roots,bool capped_refinement=false,
                       bool inactive_eta_profile=false,
                       std::unique_ptr<UndatedDtl>* proposals=nullptr) -> std::optional<std::vector<double>> {
        if(!model.reconciliation || model.eta!=0 || (model.profile_root_eta&&!inactive_eta_profile) || options.mad_rooting ||
           !fit_free_rate || (seq.current_substitution().states!=4 && !batch_lg_roots) ||
           seq.compressed_patterns().taxa.size()<4096 ||
           options.root_cache.bytes!=RootCacheLimits{}.bytes ||
           options.root_cache.entries!=RootCacheLimits{}.entries) return std::nullopt;
        const auto count=roots.size();
        if(!count) return std::nullopt;
        const auto remaining=options.max_evaluations-result.evaluations;
        std::optional<std::size_t> prefix;
        if(remaining<*count) {
            // Both directions of every selected root can depend on distant
            // clades. Keep short tails on the warm ordinary cursor.
            if(!capped_refinement || !options.batch_capped_dtl_root_prefix || options.spr_scoring_workers<4 ||
               remaining<8192 || remaining<(*count+1)/2) return std::nullopt;
            prefix=remaining;
        }
        const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
        if(!dtl) return std::nullopt;
        TimingScope timing(TimingPhase::root_scoring);
        if(prefix) return dtl->search_root_likelihoods(roots,options.spr_scoring_workers,prefix,batch_lg_roots);
        if(model.profile_root_eta&&inactive_eta_profile)
            return dtl->search_root_likelihoods_windowed(roots,options.spr_scoring_workers);
        // Reuse only within this shortlist, after the ordinary full-table
        // gates. Partial scans and close decisions keep their usual paths.
        if(proposals && options.parallel_root_profiles && options.spr_scoring_workers==8 &&
           *count>=8191 && !detail::CpuBudget::cpu_limited() && dtl->supports_positive_nni_workers()) {
            if(!*proposals) {
                try {*proposals=dtl->positive_nni_worker();}
                catch(const std::bad_alloc&) {}
                catch(const Error& error) {if(error.code()!=ExitCode::resource) throw;}
            }
            if(*proposals) {
                auto scores=(*proposals)->refinement_root_likelihoods(
                    roots,options.spr_scoring_workers,&result.root_eta_workers_used);
                if(scores || detail::CpuBudget::expired()) return scores;
            }
        }
        return dtl->search_root_likelihoods(roots,options.spr_scoring_workers,std::nullopt,batch_lg_roots);
    };
    auto table_root_score=[&](const std::optional<std::vector<double>>& table,std::size_t& index,
                              double cutoff,JointScore& score) {
        if(!table || result.evaluations>=options.max_evaluations || detail::CpuBudget::expired()) return false;
        auto proposed=score;
        proposed.reconciliation=(*table)[index++];
        proposed.update_objective();
        // The ordinary scorer resolves close decisions in its usual order.
        if(proposed.objective>=cutoff-1e-6) return false;
        score=proposed;
        ++result.evaluations;
        progress_poll();
        return true;
    };
    bool unrestricted_round=false,scanned_unrestricted=false;
    unsigned small_full_rounds=0;
    std::optional<double> positive_table_seconds;
    // A large unrestricted neighborhood can cost hundreds of local rounds.
    // Let improving local rounds finish before expanding on small gains.
    const bool large_adaptive_spr=adaptive && seq.compressed_patterns().taxa.size()>=4096;
    const auto* line=large_adaptive_spr && options.spr_stop_gain==0. && options.max_rounds>=32
        ? model.free_rate_line : nullptr;
    // The adaptive SPR line has its own schedule and a different stop gain.
    const auto* plateau=model.free_rate_line;
    if(!plateau || !plateau->restart || !plateau->restart->plateau_data ||
       options.topology_moves!="nni" || options.root_search!="fixed" || options.spr_adaptive_fitting ||
       !options.freerate_scale_step || !options.optimize_branches || options.mad_rooting ||
       !fit_free_rate || !model.fit_parameters || !model.reconciliation || model.local_msc ||
       model.profile_root_eta || detail::CpuBudget::cpu_limited() || MemoryBudget::current() ||
       std::fegetround()!=FE_TONEAREST) plateau=nullptr;
    std::size_t paired_round=0;
    double previous_gain=0;
    unsigned small_local_rounds=0,rounds_since_fit=0;
    auto refit_after_move=[&]() {
        if(!adaptive) return (!parameters_active||fit())&&all_branches(4);
        ++rounds_since_fit;
        if(parameters_active&&rounds_since_fit>=3) {
            rounds_since_fit=0;
            if(!fit()) return false;
        }
        return all_branches(1);
    };
    // Initialization and the first neighborhood may cost more than the size
    // estimate. Let that calibration round use the stage's hard ceiling.
    std::size_t peak_round_work=0;
    detail::PositiveRestart restart;
    bool release_restart=false;
    auto finish_improving_round=[&](std::size_t start,double starting_score) {
        ++result.completed_rounds;
        // A material local gain resets progress towards the practical stop.
        if(adaptive&&parameters_active&&options.spr_stop_gain>0.) {
            const double gain=result.score.objective-starting_score;
            if(options.restart_incumbent)
                release_restart=restart.release(*options.restart_incumbent-result.score.objective,
                                                gain,options.spr_stop_gain,scanned_unrestricted);
            if(gain>=options.spr_stop_gain) small_full_rounds=0;
            else if(scanned_unrestricted) ++small_full_rounds;
        }
        if(adaptive&&parameters_active&&!unrestricted_round) {
            const double gain=result.score.objective-starting_score;
            small_local_rounds=gain<1.?small_local_rounds+1:0;
            unrestricted_round=small_local_rounds>=2 ||
                               (!large_adaptive_spr && result.completed_rounds==6);
            if(unrestricted_round) {small_local_rounds=0;trace("spr-broaden");}
        } else {unrestricted_round=false;small_local_rounds=0;}
        if(options.automatic_round_allowance) {
            peak_round_work=std::max(peak_round_work,result.evaluations-start);
            const auto remaining=hard_ceiling-result.evaluations;
            const auto reserve=std::max(options.automatic_round_allowance,4*std::min(peak_round_work,hard_ceiling/4));
            options.max_evaluations=result.evaluations+std::min(remaining,reserve);
            result.evaluation_allowance=options.max_evaluations;
        }
        progress_mark("round_end");
    };
    for(std::size_t round=0;round<options.max_rounds;++round) {
        if(stop_cpu()) return result;
        if(release_restart) {
            result.stop_reason="uncompetitive-positive-restart";
            trace("stop");
            return result;
        }
        if(small_full_rounds>=2) {
            const double before=result.score.objective;
            if(!fit()||!all_branches(3)) return result;
            if(result.score.objective-before<options.spr_stop_gain) {
                result.stop_reason="two-small-unrestricted-spr-rounds";trace("stop");return result;
            }
            small_full_rounds=0;
            unrestricted_round=true;
        }
        scanned_unrestricted=false;
        const auto round_start_evaluations=result.evaluations;
        if(!parameters_active&&round>=5) {
            parameters_active=true;if(!fit()||!all_branches(2)) return result;
        }
        result.rounds=round+1;progress_round_start();const Tree current=result.tree;const double original_score=result.score.objective;
        Incumbent best{current,result.score,"none",model.eta};std::vector<Candidate> ranked;
        Tree scratch;
        auto view=[&](const Candidate& candidate)->const Tree& {
            if(const auto* tree=std::get_if<std::unique_ptr<Tree>>(&candidate.source)) return **tree;
            scratch=current;
            if(const auto* nni=std::get_if<NniMove>(&candidate.source)) apply_nni(scratch,*nni);
            else apply_spr(scratch,std::get<SprMove>(candidate.source));
            return scratch;
        };
        auto materialize=[&](Candidate& candidate)->Tree& {
            auto* tree=std::get_if<std::unique_ptr<Tree>>(&candidate.source);
            if(tree) return **tree;
            return *candidate.source.emplace<std::unique_ptr<Tree>>(std::make_unique<Tree>(view(candidate)));
        };
        auto retain=[&](const Candidate& candidate,const Tree* scored=nullptr) {
            if(candidate.score.objective>best.score.objective+1e-8)
                best={scored?*scored:view(candidate),candidate.score,candidate.action,candidate.eta};
        };
        auto retain_root=[&](const Tree& t,const JointScore& s,double eta) {if(s.objective>best.score.objective+1e-8) best={t,s,"root",eta};};
        auto commit=[&]() {
            if(!(best.score.objective>result.score.objective+1e-8)) return;
            result.tree=std::move(best.tree);result.score=best.score;model.eta=best.eta;
            ++result.accepted_moves;
            if(best.action=="root") ++result.root_moves;
            if(best.action=="spr") ++result.spr_moves;
            result.spr_moves+=best.group_size;
            trace(best.action,best.group_size);
        };
        if(options.root_search!="fixed") {
            ProgressPhase progress_phase("incumbent_root_scan");
            // adaptive currently performs the full edge scan, too. It never
            // silently drops roots or calls a sampled scan exhaustive.
            RootCandidates roots(current);
            const auto count=(options.prefer_full_dtlx_root_cache||ProgressWork::enabled())?
                roots.size():std::nullopt;
            const bool partial=options.prefer_full_dtlx_root_cache &&
                (!count || *count>options.max_evaluations-result.evaluations);
            RootCacheBudget cache_budget(model.reconciliation,partial?RootCacheLimits{}:options.root_cache);
            const double fixed_root_eta=parameters_active && model.profile_root_eta?0.:model.eta;
            const auto profile=parameters_active && model.profile_root_eta?
                RootInsideReuse::EtaProfile::active_incumbent:RootInsideReuse::EtaProfile::inactive;
            RootInsideReuse reuse(model.reconciliation,current,fixed_root_eta,profile);
            const auto weights=root_weights(current);
            RootProfileWorkers profiles(model,options,current,
                profile==RootInsideReuse::EtaProfile::active_incumbent ? roots.size() : std::nullopt);
            EtaSeedWorkers seeds(parallel_root_eta && parameters_active && !profiles.enabled()?model.reconciliation:nullptr,current,options);
            const bool inactive_eta_profile=model.batch_inactive_root_eta &&
                profile==RootInsideReuse::EtaProfile::inactive && !MemoryBudget::current();
            auto table=root_table(roots,false,inactive_eta_profile);
            if(!table && options.batch_fixed_positive_roots && model.eta>0 && !model.profile_root_eta &&
               !weights && detail::CpuBudget::wall_remaining().value_or(300.)>120.) {
                if(const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation)) {
                    const auto available=count?count:roots.size();
                    if(available && *available<=options.max_evaluations-result.evaluations) {
                        TimingScope profile_table(TimingPhase::root_scoring);
                        table=dtl->search_positive_root_likelihoods(
                            roots,model.eta,options.spr_scoring_workers,&result.root_eta_workers_used);
                    }
                }
            }
            if(stop_cpu()) return result;
            std::size_t root_index=0;
            ProgressWork work("root_edge",count);
            while(roots.next()) {
                const auto view=roots.view();const auto& t=view.tree();
                JointScore s=result.score;double eta=model.eta;++result.root_candidates;
                const bool complete=table_root_score(table,root_index,best.score.objective,s) ||
                    root_score(t,s,eta,parameters_active,weights,&view,&seeds,&profiles);
                retain_root(t,s,eta);
                if(!complete) {commit();return result;}
                work.advance();
            }
        }
        auto scan=[&](std::vector<Tree> candidates,const char* action) {
            ProgressWork work("candidate",candidates.size());
            for(auto& t:candidates) {
                JointScore s;++result.topology_candidates;
                if(!evaluate(t,s)) return false;
                Candidate c{s,model.eta,action,std::make_unique<Tree>(std::move(t))};retain(c);
                if(can_refit) ranked.push_back(std::move(c));
                work.advance();
            }
            return true;
        };
        const auto& substitution=seq.current_substitution();
        const auto taxa=seq.compressed_patterns().taxa.size();
        const bool small_lg_spr=substitution.states==20 &&
            std::ranges::equal(substitution.empirical_exchangeabilities,detail::lg_exchangeabilities);
        // A small DNA tree can still have a large unrestricted neighborhood.
        // Admit batches by the number of placements left in the pass below.
        const bool small_spr=taxa<500 && (substitution.states==4 || (taxa>=250 && small_lg_spr)) &&
            options.spr_adaptive_fitting && options.spr_scoring_workers>=4 &&
            !options.mad_rooting && !model.local_msc && !MemoryBudget::current();
        // The scan uses an immutable substitution model and source tree.
        // Refitting branch lengths before or after it needs no scalar scan.
        const bool fixed_r4_batch=taxa>=4096 && seq.uses_free_rate();
        const bool full_pattern_r4_spr=(fit_free_rate || fixed_r4_batch) &&
            (substitution.states==4||substitution.states==20) &&
            substitution.rates.size()==4 && (small_spr || (taxa>=500 && taxa<=10'000)) &&
            seq.site_block_patterns()==seq.pattern_count() &&
            std::all_of(current.nodes.begin(),current.nodes.end(),[](const auto& node){return node.leaf()||node.children.size()==2;});
        const bool r4_spr_eligible=full_pattern_r4_spr && taxa>=500;
        const bool nni_scoring_eligible=r4_spr_eligible && !MemoryBudget::current();
        // An explicit memory plan can admit DTL-only batching independently
        // of the larger sequence workspace.
        const bool budgeted_dtl_spr=r4_spr_eligible && MemoryBudget::current() && taxa<1000;
        // Large protein cut workspaces pay off on alignments with many distinct patterns.
        const bool broad_spr_scoring=nni_scoring_eligible && taxa<=2000 &&
            (taxa<1000 || substitution.states==4 || seq.pattern_count()>=taxa);
        const bool large_broad_spr=nni_scoring_eligible && taxa>=4096 &&
            options.spr_scoring_workers>=4 &&
            (substitution.states==4 ||
             (substitution.states==20 && seq.pattern_count()>=128 &&
              std::ranges::equal(substitution.empirical_exchangeabilities,detail::lg_exchangeabilities)));
        const bool local_spr_scoring=nni_scoring_eligible && taxa<1000;
        std::optional<detail::ZeroLengthSpr> zero_edges;
        const bool single_dna=taxa>=400 && taxa<1000 && substitution.states==4 && !options.spr_batching &&
            options.spr_scoring_workers==8 && !detail::CpuBudget::cpu_limited();
        if(full_pattern_r4_spr && adaptive && (options.spr_batching || single_dna) &&
           !options.mad_rooting && !model.local_msc && !MemoryBudget::current() && std::isfinite(original_score))
            zero_edges.emplace(current,seq.compressed_patterns());
        const bool single_neutral=[&] {
            if(!single_dna || !zero_edges || !substitution.free_rate || std::fegetround()!=FE_TONEAREST) return false;
            // A flushed positive length must not connect zero components.
            volatile double tiny=std::numeric_limits<double>::denorm_min();
            if(!(tiny+tiny>tiny)) return false;
            // Risk reordering single-move ties only when at least a quarter of edges are zero.
            std::size_t zeros=0;
            for(const auto& node:current.nodes) if(node.parent && node.length==0.) ++zeros;
            return 4*zeros>=current.nodes.size()-1;
        }();
        auto zero_test=[&](auto test,SprMove move) {
            if(!zero_edges) return false;
            try {return std::invoke(test,*zero_edges,move);}
            catch(const std::bad_alloc&) {
                if(!single_dna) throw;
                zero_edges.reset();
                return false;
            }
        };
        bool finite_midpoints=true;
        auto evaluate_placement=[&](const CandidateTreeView& candidate,JointScore& score,const double* sequence_score,const ReconciliationScore* reconciled=nullptr,
                                   const SprMove* placement=nullptr,
                                   std::optional<SequenceLikelihood::NniRecheckBlocks>* cold_stream=nullptr,
                                   std::unique_ptr<SequenceLikelihood>* cold_lg=nullptr,
                                   detail::SprBoundary* boundary=nullptr) {
            if(sequence_score && !std::isfinite(*sequence_score)) {
                finite_midpoints=false;
                const bool conflict=*sequence_score==-std::numeric_limits<double>::infinity() && placement &&
                    zero_test(&detail::ZeroLengthSpr::impossible,*placement);
                if(conflict) timing_count(TimingCounter::spr_impossible_sequences);
                else sequence_score=nullptr;
            }
            if(!sequence_score) {
                // The ordinary evaluator can itself dispatch a full team.
                if(boundary) {boundary->finish();reconciled=nullptr;}
                if(cold_stream) cold_stream->reset();
                if(cold_lg) cold_lg->reset();
            }
            if(!evaluate(candidate.tree(),score,&candidate,sequence_score,reconciled)) return false;
            // Recheck contenders using the usual summation order. Scoring a
            // proposal twice still consumes one joint comparison.
            // Recheck possible individual winners, and near ties at the
            // threshold for admission to a fixed NNI group. Each group
            // also gets an ordinary joint score before acceptance.
            const bool contender=can_refit || placement ||
                (batch_fixed && score.objective<=original_score+1.e-5) ||
                !std::isfinite(best.score.objective) ||
                score.objective>=best.score.objective-1e-5;
            if((sequence_score||reconciled)&&score.objective>=original_score-1e-6 && contender) {
                if(boundary) boundary->finish();
                std::optional<double> recheck_score;
                if(sequence_score) {
                    if(cold_stream)
                        recheck_score=seq.try_nni_recheck_blocks(*cold_stream,candidate);
                    else if(cold_lg)
                        recheck_score=seq.try_lg_nni_recheck(*cold_lg,candidate);
                }
                if(reconciled) {
                    const auto exact=model.reconciliation->evaluate(candidate,model.eta);
                    score.reconciliation=exact.log_likelihood;
                    score.ascertainment_correction=exact.log_ascertainment_correction;
                }
                // score.objective is still the proposal. For single moves
                // protect the 1e-8 acceptance band before and after rechecking
                // reconciliation, including the inherited sequence value.
                constexpr double neutral_margin=5e-9;
                const double ceiling=original_score+neutral_margin;
                const bool single_tie=single_neutral && sequence_score && score.objective<=ceiling &&
                    std::isfinite(score.reconciliation) &&
                    score.sequence+score.reconciliation+score.parameter_prior<=ceiling;
                // Suppressing a zero parent and splitting a zero target in
                // the same component preserves every incident length, even
                // a positive cut stem. Identity transitions only rebracket
                // products, but roundoff can reorder tied single-move ranks.
                if(placement && (options.spr_batching || single_tie) && zero_edges &&
                   result.score.sequence+score.reconciliation+score.parameter_prior<=ceiling &&
                   std::abs(score.sequence-result.score.sequence)<neutral_margin &&
                   zero_test(&detail::ZeroLengthSpr::same_component,*placement)) {
                    score.sequence=result.score.sequence;
                    timing_count(TimingCounter::spr_neutral_sequences);
                } else score.sequence=recheck_score?*recheck_score:seq.evaluate(candidate);
                score.update_objective();
            }
            return true;
        };
        const bool small_nni=full_pattern_r4_spr && small_spr && taxa>=250 &&
            options.stream_spr && options.topology_moves=="spr" && !options.nni_prefit;
        auto scan_nni=[&](ProgressWork* rescore=nullptr,std::size_t prefix=0) {
            std::optional<ProgressPhase> progress_phase;
            if(!rescore) progress_phase.emplace("nni_scan");
            if(!options.stream_nni) return scan(nni_neighbors(current),"nni");
            NniCandidates candidates(current);
            // Apply the same full-pattern NNI scorer to the medium
            // adaptive FreeRate pass. Keep the SPR workspace independent.
            const bool eligible=nni_scoring_eligible || small_nni;
            const auto count=(ProgressWork::enabled()||eligible)?candidates.size():std::nullopt;
            const bool cached=eligible&&count&&options.max_evaluations-result.evaluations>=*count;
            if(rescore && count!=prefix)
                throw Error(ExitCode::numerical,"NNI prefix changed during rescoring");
            std::optional<ProgressWork> scan_work;
            if(!rescore) scan_work.emplace("candidate",count,cached?ProgressOrder::cached_nni:ProgressOrder::unspecified);
            auto& work=rescore?*rescore:*scan_work;
            std::optional<std::vector<std::array<double,2>>> scores;
            if(cached) {
#if (defined(__APPLE__) && defined(__aarch64__) && defined(__apple_build_version__) && \
     __clang_major__ == 21 && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__)) || \
    (defined(__linux__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && !defined(__FAST_MATH__) && \
     ((defined(__aarch64__) && defined(AIOI_ARM_ORDERED_RELEASE)) || \
      (defined(__x86_64__) && defined(__OPTIMIZE__) && defined(NDEBUG))))
                constexpr unsigned parallel_threshold=8;
#else
                constexpr unsigned parallel_threshold=9;
#endif
                const unsigned workers=taxa>=4096 && options.spr_scoring_workers>=parallel_threshold ?
                    options.spr_scoring_workers : 1u;
                scores=detail::nni_sequence_likelihoods(current,seq.compressed_patterns(),substitution,workers);
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,
                    std::min({workers,64u,static_cast<unsigned>(seq.pattern_count())}));
                if(!scores) {stop_cpu();return false;}
            }
            detail::SprDtlNeighborhood::NniScores dtl_scores;
            std::unique_ptr<PositiveNniScores> positive_nni;
            const UndatedDtl* positive_dtl=nullptr;
            std::optional<detail::LosslessSprScore> one_state;
            if(cached && taxa>=4096 && model.eta>0 && !options.mad_rooting &&
               options.spr_scoring_workers>=4 && !detail::CpuBudget::cpu_limited() &&
               options.inside_cache.bytes==InsideCacheLimits{}.bytes &&
               options.inside_cache.entries==InsideCacheLimits{}.entries) {
                const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                // Root trials use a local eta. The NNI cursor keeps model.eta
                // until commit, including its prior and ordinary contender rechecks.
                if(model.profile_root_eta) {
                    if(dtl && model.eta<=1. && !model.local_msc && model.free_rate_line &&
                       detail::can_share_profiled_nni(*dtl,options,model.free_rate_line->model,
                                                      taxa,original_score,rescore!=nullptr))
                        positive_dtl=dtl;
                } else if(dtl && dtl->can_screen_lossless_spr(current,model.eta)) one_state.emplace(*dtl,model.eta);
                else if(dtl && dtl->supports_positive_nni_workers()) positive_dtl=dtl;
            }
            unsigned positive_worker_limit=8;
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__ == 13 && defined(AIOI_ARM_ORDERED_RELEASE) && defined(__OPTIMIZE__) && defined(NDEBUG) && !defined(__FAST_MATH__)
            // On the larger DNA workspace, sixteen private scorers shorten
            // the ordered reconciliation phase with a bounded extra cache.
            if(positive_dtl && substitution.states==4 && taxa>=8192 && options.spr_scoring_workers>=16 &&
               positive_dtl->extinction().size()>=1023)
                positive_worker_limit=16;
#endif
            const auto positive_workers=std::min(options.spr_scoring_workers,positive_worker_limit);
            std::size_t positive_begin=0;
            auto start_positive_scores=[&](std::size_t begin) {
                try {
                    if(taxa>=8192 && positive_workers>=8 &&
                       positive_dtl->extinction().size()>detail::DtlGraftLikelihood::dense_max_states) {
                        // Reserve a full outside row and score metadata per
                        // node in addition to the shared placement workspace.
                        constexpr auto budget=std::size_t{4}<<30;
                        const auto row_bytes=positive_dtl->extinction().size()*sizeof(double)+64;
                        if(current.nodes.size()<budget/row_bytes) {
                            const auto extra=current.nodes.size()*row_bytes;
                            TimingScope timing(TimingPhase::dtl_nni_scoring);
                            const double table_started=detail::monotonic_seconds();
                            positive_table_seconds.reset();
                            try {
                                auto table=detail::DtlGraftLikelihood::make(
                                    *positive_dtl,current,positive_workers,0,budget-extra,model.eta);
                                if(table) dtl_scores=table->nni_scores();
                            } catch(const Error& error) {
                                if(error.code()!=ExitCode::numerical) throw;
                            }
                            if(!dtl_scores.values.empty()) {
                                positive_table_seconds=detail::monotonic_seconds()-table_started;
                                return;
                            }
                            if(detail::CpuBudget::expired()) return;
                        }
                    }
                    // A declined or empty table leaves profiled scans on the ordinary cursor.
                    if(model.profile_root_eta) return;
                    positive_nni=std::make_unique<PositiveNniScores>(current,candidates,*positive_dtl,
                        model.eta,*count-begin,positive_workers);
                    positive_begin=begin;
                    result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,positive_workers);
                } catch(const std::bad_alloc&) {
                } catch(const std::system_error&) {
                }
            };
            // Work beyond the first lane only helps after the consumer
            // reaches it. Under a deadline, measure the current serial
            // prefix and leave room for lane warmup and uneven work.
            constexpr std::size_t pilot_placements=32;
            // A completed shared pass measures the whole neighborhood
            // directly. Reserve twice that wall time before skipping the
            // next serial pilot. Keep the pilot for the first pass and
            // whenever a deadline is close or no table was available.
            const auto time_left=detail::CpuBudget::wall_remaining();
            const bool positive_pilot=positive_dtl && time_left &&
                (!positive_table_seconds || *time_left<2.*positive_table_seconds.value());
            const double pilot_started=positive_pilot?detail::monotonic_seconds():0.;
            if(positive_dtl && !positive_pilot) start_positive_scores(0);
            if(cached && taxa>=4096 && model.eta==0 && !options.mad_rooting && options.spr_scoring_workers>=4 &&
               options.inside_cache.bytes==InsideCacheLimits{}.bytes && options.inside_cache.entries==InsideCacheLimits{}.entries) {
                if(const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation); dtl && dtl->extinction().size()>=511) {
                    try {
                        dtl_scores=detail::SprDtlNeighborhood::score_nni(current,*dtl,options.spr_scoring_workers);
                    } catch(const Error& error) {
                        if(error.code()!=ExitCode::numerical) throw;
                    }
                    if(stop_cpu()) return false;
                }
            }
            std::optional<SequenceLikelihood::NniRecheckBlocks> cold_stream;
            const bool allow_cold_stream=options.stream_cold_nni_rechecks && scores &&
                taxa==10'000 && seq.pattern_count()==768;
            std::unique_ptr<SequenceLikelihood> cold_lg;
            const bool allow_cold_lg=options.pad_cold_lg_nni_rechecks && scores && model.eta==0 &&
                taxa==10'000 && seq.pattern_count()==256 && seq.can_pad_cold_lg_nni_recheck();
            std::size_t position=0;
            while(candidates.next()) {
                JointScore s;
                if(!rescore) ++result.topology_candidates;
                const auto view=candidates.view();
                if(position==0 && cached)
                    seq.prepare_nni_scale_order(current,view);
                const auto move=candidates.move();
                const double* proposed=scores?&(*scores)[move.child][move.which]:nullptr;
                std::optional<ReconciliationScore> reconciliation;
                if(one_state) reconciliation=one_state->score(view);
                else if(positive_nni) {
                    try {
                        reconciliation=positive_nni->take(position-positive_begin);
                    } catch(const std::bad_alloc&) {
                        positive_nni.reset();
                    } catch(const std::system_error&) {
                        positive_nni.reset();
                    }
                }
                if(!dtl_scores.values.empty()) {
                    const double value=dtl_scores.values[move.child][move.which];
                    if(std::isfinite(value)) reconciliation=ReconciliationScore{
                        value-dtl_scores.ascertainment,dtl_scores.ascertainment,value,0};
                }
                // Materialized proposals can have individually fitted lengths.
                // Keep their position in the cursor but score the stored tree.
                const auto* fitted=rescore ? std::get_if<std::unique_ptr<Tree>>(&ranked[position].source) : nullptr;
                if(fitted) {
                    auto& c=ranked[position];
                    if(!evaluate(**fitted,c.score)) return false;
                    c.eta=model.eta;retain(c);
                } else {
                    if(!evaluate_placement(view,s,proposed,reconciliation?&*reconciliation:nullptr,nullptr,
                                           allow_cold_stream?&cold_stream:nullptr,
                                           allow_cold_lg?&cold_lg:nullptr)) return false;
                    Candidate c{s,model.eta,"nni",move};retain(c,&candidates.tree());
                    if(rescore) {
                        const auto* old=std::get_if<NniMove>(&ranked[position].source);
                        if(!old || old->child!=move.child || old->which!=move.which)
                            throw Error(ExitCode::numerical,"NNI cursor mismatch during rescoring");
                        ranked[position]=std::move(c);
                    } else if(can_refit || (batch_fixed && s.objective>original_score+1.e-8))
                        ranked.push_back(std::move(c));
                }
                work.advance();
                ++position;
                if(positive_pilot && position==pilot_placements) {
                    const auto remaining=*count-position;
                    const double estimate=2.*(detail::monotonic_seconds()-pilot_started)*
                        double(remaining)/double(pilot_placements*positive_workers);
                    if(const auto wall=detail::CpuBudget::wall_remaining();wall && *wall>=estimate)
                        start_positive_scores(position);
                }
            }
            cold_stream.reset();
            return true;
        };
        // A nearby pass can finish soon enough to use its shortlist. Track
        // each cut's two outward directions relative to its parent.
        using DirectionScores=std::array<double,2>;
        std::vector<DirectionScores> nearby_scores;
        std::vector<std::size_t> first,last;
        auto direction=[&](SprMove move) {
            const auto parent=*current.nodes[move.pruned].parent;
            const auto& children=current.nodes[parent].children;
            const auto sibling=children[children[0]==move.pruned?1:0];
            return unsigned(first[sibling]<=first[move.target] && first[move.target]<last[sibling]);
        };
        // Ranked SPR moves form an ordered subsequence of the retained scan.
        std::optional<std::size_t> ranked_spr_radius;
        struct RankedPlacement {std::size_t ordinal;SprMove move;JointScore score;};
        struct ImprovingPlacement {SprMove move;double score;};
        std::array<std::vector<RankedPlacement>,3> spr_prefixes;
        std::vector<RankedPlacement> spr_required;
        std::vector<ImprovingPlacement> improving_spr;
        std::vector<std::size_t> retained_spr_ordinals;
        std::optional<std::size_t> streamed_spr_total;
        std::size_t streamed_spr_prefix=0;
        bool recheck_small_spr_ranks=false;
        bool ordinary_lg_replay=false;
        bool streamed_x1_dna=false;
        bool invalid_streamed_score=false;
        const auto component_refinements=std::min<std::size_t>(4,options.candidate_refinements);
        const std::array<std::size_t,3> shortlist_limits{
            std::max<std::size_t>(options.candidate_refinements,adaptive?8:32),
            std::max<std::size_t>(component_refinements,adaptive?3:8),
            std::max<std::size_t>(component_refinements,adaptive?3:8)};
        constexpr double tie_tolerance=1.e-6;
        auto rank_streamed=[&](const RankedPlacement& entry) {
            if(!detail::valid_candidate_score(entry.score)) {
                invalid_streamed_score=true;
                return;
            }
            for(unsigned criterion=0;criterion<3;++criterion)
                detail::keep_candidate_score_prefix(spr_prefixes[criterion],entry,criterion,shortlist_limits[criterion]);
            if(recheck_small_spr_ranks) {
                // Smaller workspaces resolve attachment ties by a full
                // recheck. Each prefix threshold can only increase.
                for(unsigned k=0;k<3;++k) {
                    if(detail::near_candidate_prefix(spr_prefixes[k],entry.score,k,shortlist_limits[k],tie_tolerance)) {
                        spr_required.push_back(entry);
                        break;
                    }
                }
            }
        };
        auto validate_streamed_scores=[&] {
            if(invalid_streamed_score) throw Error(ExitCode::numerical,"NaN candidate score in topology selection");
        };
        auto restore_ranked=[&](std::map<std::size_t,Candidate>& materialized) {
            // Restoring scan order preserves stable ties between the NNI
            // prefix and SPR placements, including the exploratory positions.
            auto keep=std::move(spr_required);
            spr_required.clear();
            for(auto& heap:spr_prefixes) {
                keep.insert(keep.end(),heap.begin(),heap.end());
                heap.clear();
            }
            std::sort(keep.begin(),keep.end(),[](const auto& a,const auto& b){return a.ordinal<b.ordinal;});
            keep.erase(std::unique(keep.begin(),keep.end(),[](const auto& a,const auto& b){return a.ordinal==b.ordinal;}),keep.end());
            ranked.resize(streamed_spr_prefix);
            retained_spr_ordinals.clear();
            for(const auto& retained:keep) {
                retained_spr_ordinals.push_back(retained.ordinal);
                auto found=materialized.find(retained.ordinal);
                if(found!=materialized.end()) ranked.push_back(std::move(found->second));
                else ranked.push_back({retained.score,model.eta,"spr",retained.move});
            }
        };
        const bool prefetch_spr=std::getenv("AIOI_PREFETCH_SPR")!=nullptr;
        auto evaluate_spr=[&](const CandidateTreeView& candidate,SprMove move,JointScore& score,
                              std::optional<detail::SprSequenceLikelihood>& batch,detail::DtlGraftLikelihood* grafts=nullptr,
                              detail::SprDtlScores* parallel=nullptr, detail::SprNeighborhoodStream* large=nullptr,
                              detail::SprBoundary* boundary=nullptr,
                              const std::optional<ReconciliationScore>* prepared=nullptr) {
            std::optional<double> likelihood;
            if(parallel && prefetch_spr)
                parallel->prefetch(options.max_evaluations-result.evaluations);
            if(batch&&result.evaluations<options.max_evaluations) {
                likelihood=batch->score(move.pruned,move.target,options.max_evaluations-result.evaluations);
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,batch->workers_used());
                if(boundary) result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,boundary->activity().peak());
                if(!likelihood) {stop_cpu();return false;}
            }
            std::optional<ReconciliationScore> reconciliation;
            // An empty prepared slot calls for direct reconciliation on a short cut.
            if(prepared) reconciliation=*prepared;
            else if(grafts && result.evaluations<options.max_evaluations) {
                reconciliation=grafts->score(move.pruned,move.target,options.max_evaluations-result.evaluations);
                if(!reconciliation) {stop_cpu();return false;}
            }
            if(reconciliation && !std::isfinite(reconciliation->log_likelihood)) reconciliation.reset();
            if(parallel && result.evaluations<options.max_evaluations) {
                reconciliation=parallel->next(move,options.max_evaluations-result.evaluations);
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,parallel->workers_used());
                if(!reconciliation) {stop_cpu();return false;}
            }
            if(large && result.evaluations<options.max_evaluations) {
                reconciliation=large->next(move,options.max_evaluations-result.evaluations);
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,large->workers_used());
                if(stop_cpu())return false;
            }
            if(boundary) {
                reconciliation=boundary->take(move);
                if(!reconciliation && stop_cpu()) return false;
            }
            return evaluate_placement(candidate,score,likelihood?&*likelihood:nullptr,
                                      reconciliation?&*reconciliation:nullptr,&move,nullptr,nullptr,boundary);
        };
        const auto current_large_dtl=[&] {
            return large_broad_spr && !options.mad_rooting && !model.local_msc ?
                dynamic_cast<const UndatedDtl*>(model.reconciliation) : nullptr;
        };
        auto can_batch_spr=[&](std::size_t radius,std::optional<std::size_t> unrestricted_size,bool lossless_broad) {
            const bool large_local=radius==4 && !options.spr_staging && nni_scoring_eligible && taxa>=4096 &&
                options.spr_scoring_workers>=4 && detail::SprSequenceLikelihood::supports_large_local(substitution.states);
            const bool broad=unrestricted_size && (broad_spr_scoring || (large_broad_spr && (model.eta==0 || lossless_broad)));
            return (broad || (radius>0 && radius<=4 && local_spr_scoring) || large_local) &&
                   options.max_evaluations-result.evaluations>=current.nodes.size();
        };
        auto prepare_dtl_grafts=[&](bool eligible,std::size_t radius,auto&& has_placements) -> std::unique_ptr<detail::DtlGraftLikelihood> {
            // Single-move protein shortlists can differ at tied attachment scores.
            // The grouped path rechecks additions with the ordinary objective.
            if(!eligible || (substitution.states==20 && !options.spr_batching) || taxa>=1000 ||
               options.inside_cache.bytes<InsideCacheLimits{}.bytes || options.inside_cache.entries<InsideCacheLimits{}.entries ||
               !options.spr_adaptive_fitting || options.mad_rooting || (model.eta!=0 && (radius || !options.spr_batching))) return {};
            const auto* undated=dynamic_cast<const UndatedDtl*>(model.reconciliation);
            if(!undated || radius>4 || (model.eta>0 &&
               undated->extinction().size()>detail::DtlGraftLikelihood::dense_max_states)) return {};
            const auto minimum=detail::DtlGraftLikelihood::minimum_placements(*undated,current.nodes.size());
            if(!minimum || (*minimum && (options.max_evaluations-result.evaluations<*minimum ||
                                         !has_placements(*minimum)))) return {};
            if(detail::CpuBudget::expired()) return {};
            return detail::DtlGraftLikelihood::make(*undated,current,options.spr_scoring_workers,radius,detail::DtlGraftLikelihood::default_workspace_bytes,model.eta);
        };
        constexpr std::size_t small_spr_minimum=2048;
        auto small_spr_has_work=[&](std::size_t radius, auto&& has_placements, bool rescoring=false) {
            // The initial positive-eta scan can pair sequence and DTLX workers.
            // Replay skips fitted trees, so share only the sequence calculation
            // and keep the ordinary reconciliation cursor and shortlist checks.
            const bool supported_radius=model.eta==0 ? radius<=4 :
                radius==4 || (rescoring && !radius && substitution.states==4);
            return small_spr && full_pattern_r4_spr && supported_radius &&
                options.max_evaluations-result.evaluations>=small_spr_minimum &&
                has_placements(small_spr_minimum);
        };
        // Full-list replay chooses its backend at the first inherited SPR,
        // after charging any leading fitted trees against the new budget.
        auto prepare_ranked_replay=[&](const SprCandidates& replay,auto&& has_placements,
                                       auto& batch,auto& grafts) {
            const auto radius=*ranked_spr_radius;
            recheck_small_spr_ranks=small_spr_has_work(radius,has_placements,true);
            const auto* dtl=current_large_dtl();
            const bool lossless=dtl && dtl->can_screen_lossless_spr(current,model.eta);
            if(can_batch_spr(radius,replay.unrestricted_size(),lossless) || recheck_small_spr_ranks)
                batch.emplace(current,seq.compressed_patterns(),seq.current_substitution(),radius,options.spr_scoring_workers);
            grafts=prepare_dtl_grafts(bool(batch),radius,has_placements);
        };
        std::map<std::size_t,Candidate> fitted_spr;
        auto scan_spr=[&](std::size_t radius, bool learn, bool filter, ProgressWork* rescore=nullptr) {
            std::optional<ProgressPhase> progress_phase;
            if(!rescore) progress_phase.emplace(learn?"spr_radius2":filter?"spr_radius4_screened":"spr_scan");
            // A fit can replace the reconciliation model between passes.
            const auto* large_dtl=current_large_dtl();
            const bool lossless_broad=large_dtl && large_dtl->can_screen_lossless_spr(current,model.eta);
            auto fitted=fitted_spr.begin();
            if(!options.stream_spr) return scan(spr_neighbors(current,radius),"spr");
            SprCandidates candidates(current,radius);
            const bool track_work=ProgressWork::enabled();
            // Large fixed-model runs also need the count to admit batch scoring.
            const bool fixed_broad_batch=!can_refit && !radius && large_broad_spr &&
                (model.eta==0 || lossless_broad || (taxa>=8192 && options.spr_scoring_workers>=8)) &&
                options.max_evaluations-result.evaluations>=current.nodes.size();
            const auto size=(can_refit||track_work||fixed_broad_batch)?candidates.unrestricted_size():std::nullopt;
            if(rescore && (!size || size!=streamed_spr_total))
                throw Error(ExitCode::numerical,"SPR neighborhood changed during rescoring");
            const bool keep_ranked=can_refit&&(rescore||!size||*size<=options.max_evaluations-result.evaluations);
            if(keep_ranked&&!MemoryBudget::current()) ranked_spr_radius=radius;
            std::unique_ptr<detail::SprDtlScores> parallel;
            std::unique_ptr<detail::SprBoundary> boundary;
            detail::SprScoringActivity x1_activity;
            std::optional<detail::SprSequenceLikelihood> batch;
            auto has_placements=[&](std::size_t minimum) {
                return size ? *size-fitted_spr.size()>=minimum : candidates.has_remaining(minimum);
            };
            const bool use_batches=!rescore || ranked_spr_radius.has_value();
            bool pending_dna_replay=rescore && streamed_x1_dna;
            const bool small_spr_batch=use_batches && !filter && small_spr_has_work(radius,has_placements,rescore!=nullptr);
            if(keep_ranked) recheck_small_spr_ranks=small_spr_batch;
            const bool batch_sequence=use_batches && !pending_dna_replay &&
                (can_batch_spr(radius,size,lossless_broad) || small_spr_batch);
            const bool medium_positive_spr=taxa<500 && !pending_dna_replay && !(rescore && ordinary_lg_replay) && fit_free_rate &&
                (substitution.states==4 || (taxa>=253 && substitution.states==20)) && substitution.rates.size()==4 &&
                seq.site_block_patterns()==seq.pattern_count() && !MemoryBudget::current() &&
                size && *size>=8192 && options.max_evaluations-result.evaluations>=8192 &&
                std::all_of(current.nodes.begin(),current.nodes.end(),[](const auto& node) {
                    return node.leaf() || node.children.size()==2;
                });
            const bool positive_local=!filter && radius==4 && model.eta>0 &&
                (small_spr_batch || (local_spr_scoring && batch_sequence &&
                 options.max_evaluations-result.evaluations>=small_spr_minimum &&
                 has_placements(small_spr_minimum)));
            const bool parallel_dtlx=!rescore && !filter && model.eta>0 && taxa<1000 &&
                (positive_local || (!radius && size && (batch_sequence || medium_positive_spr))) &&
                options.spr_adaptive_fitting && !options.mad_rooting &&
                options.spr_scoring_workers>=8 && options.inside_cache.bytes==InsideCacheLimits{}.bytes &&
                options.inside_cache.entries==InsideCacheLimits{}.entries;
            const unsigned available=std::min(options.spr_scoring_workers,64u);
            const unsigned sequence_lanes=available/4;
            auto x1_grafts=model.eta>0 && !radius && (batch_sequence || medium_positive_spr) && !filter && size?
                prepare_dtl_grafts(true,0,has_placements):nullptr;
            // A broad scan amortizes the species solver over two full
            // cuts. A radius-four scan shares outside messages across
            // the small neighborhoods and keeps the same worker limit.
            const bool wide_x1=!radius && !lossless_broad && large_broad_spr && taxa>=8192 &&
                available>=8 && options.max_evaluations-result.evaluations>=2*current.nodes.size();
            const bool local_x1=radius==4 && batch_sequence && taxa>=4096 && available==8;
            if(!x1_grafts && !filter && !learn && (wide_x1 || local_x1) && model.eta>0 &&
               !options.mad_rooting && !model.local_msc && !detail::CpuBudget::cpu_limited() &&
               !MemoryBudget::current() && options.inside_cache.bytes==InsideCacheLimits{}.bytes &&
               options.inside_cache.entries==InsideCacheLimits{}.entries) {
                if(const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                   dtl && dtl->extinction().size()>detail::DtlGraftLikelihood::dense_max_states &&
                   dtl->supports_positive_nni_workers())
                    x1_grafts=detail::DtlGraftLikelihood::make(*dtl,current,available,radius,
                        std::size_t{4}<<30,model.eta);
            }
            if(parallel_dtlx && !x1_grafts) {
                if(const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                   dtl && (dtl->extinction().size()<63 || medium_positive_spr || positive_local))
                    parallel=detail::SprDtlScores::make(candidates,*dtl,available-sequence_lanes,options.inside_cache,model.eta);
            }
            // Root profiling does not vary eta during an SPR pass. On replay
            // test the newly fitted backend again and stop before fitted trees.
            if(!radius && !filter && !learn && size && batch_sequence && large_dtl &&
               !lossless_broad && !parallel && !x1_grafts && std::isfinite(original_score))
                boundary=detail::SprBoundary::make(*large_dtl,options,model.eta,current.nodes.size(),
                    std::min(*size,options.max_evaluations-result.evaluations));
            const auto* spec=model.free_rate_line?&model.free_rate_line->model:nullptr;
            const bool screen_x1=x1_grafts && !radius && taxa>=8192 &&
                options.max_evaluations-result.evaluations>=640'000;
            const bool x1_projection=screen_x1 && large_dtl &&
                detail::large_spr_r4(substitution,spec,model.profile_root_eta) &&
                detail::can_screen_x1(*large_dtl,options,best.score.objective,rescore!=nullptr);
            // On trees with identities the boundary workspace checks the
            // actual full and half matrices, fused edge and all path scales.
            // Its caller must keep both endpoints away from every identity.
            std::vector<unsigned char> x1_protected;
            if(x1_projection && model.profile_root_eta && substitution.states==4) {
                try {x1_protected=detail::SprClade::protected_edges(current);}
                catch(const std::bad_alloc&) {} // The positive-only guard rejects identities.
            }
            const auto make_batch=[&](bool graft_batch=false) {
                if(batch_sequence || parallel || graft_batch)
                    batch.emplace(current,seq.compressed_patterns(),seq.current_substitution(),radius,
                                  parallel?sequence_lanes:options.spr_scoring_workers,
                                  parallel?&parallel->activity():boundary?&boundary->activity():
                                  x1_protected.empty()?nullptr:&x1_activity);
            };
            // A pass without component rankings only uses the joint score.
            // Preserve the ordinary midpoint calculation for every possible
            // placement and charge proven zeros in the same order.
            const UndatedDtl* lossless=nullptr;
            const UndatedDtl* direct_lossless=nullptr;
            if(!keep_ranked && ((!radius && batch_sequence) || (radius && !batch_sequence)) &&
               !parallel && !filter && !learn && !options.mad_rooting && !model.local_msc && !model.profile_root_eta &&
               std::isfinite(original_score)) {
                if(const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                   dtl && dtl->can_screen_lossless_spr(current,model.eta)) {
                    if(radius) direct_lossless=dtl;
                    else lossless=dtl;
                }
            }
            if(!lossless) make_batch(bool(x1_grafts));
            std::optional<detail::SprNeighborhoodStream> large;
            if(!filter && nni_scoring_eligible && taxa>=4096 && model.eta==0 && !options.mad_rooting &&
               options.inside_cache.bytes==InsideCacheLimits{}.bytes && options.inside_cache.entries==InsideCacheLimits{}.entries &&
               options.max_evaluations-result.evaluations>=1024) {
                const auto* dtl=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                if(dtl && dtl->extinction().size()>=511 && detail::SprDtlNeighborhood::supports(*dtl))
                    large.emplace(current,*dtl,candidates,options.spr_scoring_workers);
            }
            if(lossless && large) {lossless=nullptr;make_batch();}
            if(large) direct_lossless=nullptr;
            const auto charge_impossible=[&](JointScore& score,std::size_t count=1) {
                if(result.evaluations>=options.max_evaluations || detail::CpuBudget::expired()) {
                    result.budget_exhausted=true;
                    result.stop_reason=evaluation_limit_reason();
                    return false;
                }
                // The pass consumes only the joint score for impossible moves.
                score.objective=-std::numeric_limits<double>::infinity();
                result.evaluations+=count;
                timing_count(TimingCounter::dtl_lossless_spr_checks,count);
                timing_count(TimingCounter::dtl_lossless_spr_zero,count);
                timing_count(TimingCounter::spr_zero_skipped_sequence,count);
                progress_poll();
                return true;
            };
            std::vector<std::array<NodeId,3>> support;
            if(lossless) support=lossless->lossless_spr_ancestors(current);
            const auto disjoint=[&](SprMove m) {
                // Without transfer or loss a nonzero clade maps to its LCA.
                // Each meet climbs at most one species edge. Even if X1
                // bypasses the new join or one of its children, both LCAs
                // must meet within two edges of each. An ancestral target's
                // old LCA already contains the prune, so it is the LCA of
                // that pair after regrafting and satisfies the same bound.
                const auto& a=support[m.pruned];
                const auto& b=support[m.target];
                for(auto x:a) for(auto y:b) if(x==y) return false;
                return true;
            };
            std::optional<SprCandidates> probe;
            std::optional<detail::LosslessSprScore> exact_support;
            if(lossless) {
                probe.emplace(candidates);
                exact_support.emplace(*lossless,model.eta);
            }
            std::vector<SprMove> possible;
            const auto scan_start=result.evaluations;
            std::vector<std::size_t> positions;
            std::vector<double> sparse_scores;
            std::size_t sparse_left=0,next_possible=0;
            auto prepare_sparse=[&] {
                constexpr std::size_t check_interval=1024;
                const std::size_t capacity=taxa>=8192?2'097'152:262'144;
                const std::size_t max_cuts=taxa>=8192?128:32;
                const auto limit=std::min(capacity,options.max_evaluations-result.evaluations);
                possible.clear();positions.clear();next_possible=0;
                std::size_t cuts=0;
                while(sparse_left<limit) {
                    if(stop_cpu()) return false;
                    const auto room=std::min(check_interval-sparse_left%check_interval,limit-sparse_left);
                    const auto skipped=probe->skip_deferred(room,support);
                    sparse_left+=skipped;
                    if(skipped<room) {
                        if(!probe->next_deferred()) break;
                        ++sparse_left;
                        const auto move=probe->move();
                        if(!disjoint(move) && !lossless->zero_lossless_spr(probe->view(),model.eta)) {
                            if(possible.empty() || possible.back().pruned!=move.pruned) ++cuts;
                            possible.push_back(move);
                            positions.push_back(result.evaluations+sparse_left-1);
                        }
                    }
                    if(sparse_left%check_interval==0 && possible.size()>=sparse_left/32) {
                        lossless=nullptr;probe.reset();batch.reset();make_batch();
                        return true;
                    }
                    if(cuts==max_cuts) break;
                }
                if(possible.empty()) return true;
                if(!batch) {
                    make_batch();
                    if(size && *size<=options.max_evaluations-scan_start) batch->enable_sparse_outside();
                }
                auto scores=batch->score_selected(possible);
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,batch->workers_used());
                if(!scores) {stop_cpu();return false;}
                sparse_scores=std::move(*scores);
                return true;
            };
            auto grafts=model.eta>0 ? std::move(x1_grafts) : prepare_dtl_grafts(use_batches && (batch || budgeted_dtl_spr) &&
                (size || radius==2 || radius==4) && !filter,radius,has_placements);
            const bool medium=taxa>=400 && taxa<1000 && batch && grafts && !parallel &&
                adaptive && fit_free_rate && options.candidate_refinements &&
                !MemoryBudget::current() && std::isfinite(original_score);
            // These passes already use graft scores at the current eta.
            // Enable pruning only after checking the actual projections.
            const bool ranked_medium=medium && !radius && keep_ranked && options.spr_scoring_workers==8;
            const bool x1_dna=ranked_medium && !rescore && size && substitution.states==4 &&
                full_pattern_r4_spr && std::isfinite(best.score.objective) && medium_x1_dna(model,options,taxa) &&
                batch->enable_medium_screen();
            const bool guarded=x1_dna || (ranked_medium &&
                ((single_dna && model.eta==0) ||
                 (options.spr_batching && small_lg_spr && model.eta>0)) &&
                batch->enable_medium_screen());
            const bool can_screen=guarded || (medium && options.spr_batching && model.eta==0);
            // Full SPR scans can visit hundreds of millions of placements.
            // Only the rank prefixes, the original exploratory positions and
            // candidates eligible for greedy batching need to survive the scan.
            const bool compact_ranked=rescore || (keep_ranked && size && *size>=4 && options.optimize_branches &&
                !radius && !filter && !learn && !model.local_msc && !options.mad_rooting &&
                (!small_spr || can_screen) &&
                (taxa>=4096 || can_screen || std::getenv("AIOI_TEST_SPR_RANK_STREAM")) &&
                std::ranges::none_of(ranked,[](const auto& entry){return std::holds_alternative<SprMove>(entry.source);}));
            std::array<std::size_t,4> exploratory_ordinals{};
            std::size_t next_exploratory=exploratory_ordinals.size();
            if(compact_ranked && !rescore) {
                // Below 500 tips the positive LG scan can create its
                // sequence batch via X1 grafts alone. The old full-list
                // replay requires independent batch eligibility.
                ordinary_lg_replay=guarded && small_lg_spr && !batch_sequence;
                streamed_x1_dna=x1_dna;
                streamed_spr_total=*size;
                streamed_spr_prefix=ranked.size();
                if(options.candidate_refinements) {
                    const auto total=streamed_spr_prefix+*streamed_spr_total;
                    for(std::size_t i=0;i<4;++i) exploratory_ordinals[i]=i*total/4;
                    next_exploratory=static_cast<std::size_t>(std::lower_bound(exploratory_ordinals.begin(),
                        exploratory_ordinals.end(),streamed_spr_prefix)-exploratory_ordinals.begin());
                }
            }
            const auto progress_order=size && taxa>=4096 && (batch_sequence || large)
                ? ProgressOrder::batched_spr : ProgressOrder::unspecified;
            std::optional<ProgressWork> scan_work;
            if(!rescore) scan_work.emplace(size?"candidate":"prune_entry",
                track_work?std::optional{size.value_or(candidates.prune_scan_size())}:std::nullopt,progress_order);
            auto& work=rescore?*rescore:*scan_work;
            std::size_t ordinal=0;
            const bool greedy_batch=!rescore && compact_ranked && adaptive && options.spr_batching && fit_free_rate;
            std::optional<SprCandidates> ahead;
            // An unrestricted large neighborhood has the same fixed-rate
            // reconciliation before sequence scoring. When a pass cannot
            // produce a shortlist, only the incumbent's recheck band matters.
            const bool large_panel=(screen_x1 || (large && options.max_evaluations-result.evaluations>=1'000'000)) &&
                batch && size && !radius && !filter && !learn &&
                !model.local_msc && !options.mad_rooting && !MemoryBudget::current() &&
                (compact_ranked || !keep_ranked) && std::isfinite(original_score);
            // Eta-zero profiling also admits fitted replay. Recheck the live
            // backend and require parsed R4 metadata on each pass.
            const bool profiled_zero=large_panel && model.profile_root_eta && large && large_dtl &&
                model.eta==0. && taxa>=8192 && spec && !detail::CpuBudget::cpu_limited() &&
                std::fegetround()==FE_TONEAREST &&
                detail::can_screen_transfer(*large_dtl,options,best.score.objective) &&
                detail::large_spr_r4(seq.current_substitution(),spec,true);
            // Root trials keep their own eta until commit. The initial SPR
            // pass uses the current graft scores and prior throughout. An NNI
            // can join incompatible zero-length tips on a feasible source.
            // Its midpoint says nothing about a separately guarded SPR cut.
            // Never extend the unguarded filter or fitted replay to profiling.
            bool guarded_x1=false;
            if(large_panel && x1_projection) {
                if(substitution.states==20) guarded_x1=batch->enable_transfer_lg_screen(false);
                else if(!x1_protected.empty()) guarded_x1=guarded_zero_dna(current,substitution);
                else try {
                    if(detail::SprClade::supported(current,substitution,*size,&*batch)) {
                        // Require checked projections and path scales even at
                        // ordinary rates. Above 100, supported already did so.
                        guarded_x1=std::ranges::max(substitution.rates)>100. ||
                            batch->enable_high_rate_guard(current,substitution);
                        if(guarded_x1 && seq.pattern_count()<=1536) batch->enable_dna_panel_reuse();
                    }
                } catch(const std::bad_alloc&) {} // Keep the ordinary graft scan.
                if(stop_cpu()) return false;
            }
            const bool profiled_x1=model.profile_root_eta && guarded_x1;
            const bool screen_large=large_panel && (!model.profile_root_eta || profiled_zero || profiled_x1);
            // Impossible joins can still be nominated on sequence
            // alone. Preserve that list and every exploratory position.
            const bool check_sequence=compact_ranked && lossless_broad && batch && !parallel &&
                !large && !grafts && options.candidate_refinements && !MemoryBudget::current() &&
                std::isfinite(original_score);
            if(check_sequence) {
                support=large_dtl->lossless_spr_ancestors(current);
                exact_support.emplace(*large_dtl,model.eta);
            }
            if((compact_ranked && can_screen) || screen_large || check_sequence) {
                try {ahead.emplace(candidates);}
                catch(const std::bad_alloc&) {if(!guarded && !profiled_zero && !profiled_x1) throw;}
            }
            // Rebuild from the current rate generation, including on replay.
            // Boundary admission already checks the model, caches, budgets,
            // worker count and full-pattern workspace. Bind any extra
            // sequence safeguards to this generation's actual matrices.
            std::unique_ptr<detail::CladeRecBound> clade;
            std::vector<unsigned char> clade_protected;
            if(boundary && !ahead && !large && !grafts && !model.profile_root_eta && finite_midpoints &&
               (!keep_ranked || compact_ranked) && std::isfinite(best.score.objective) && batch) {
                try {
                    if(detail::SprClade::supported(current,seq.current_substitution(),
                        std::min(*size,options.max_evaluations-result.evaluations),&*batch))
                        clade=detail::CladeRecBound::make(current,*large_dtl);
                    if(clade) {
                        clade_protected=detail::SprClade::protected_edges(current);
                        ahead.emplace(candidates);
                    }
                } catch(const std::bad_alloc&) {clade.reset();}
                if(stop_cpu()) return false;
            }
            if((clade || profiled_zero) && rescore && options.candidate_refinements)
                for(std::size_t i=0;i<4;++i)
                    exploratory_ordinals[i]=i*(streamed_spr_prefix+*size)/4;
            // The lossless pass still ranks impossible joins by sequence.
            // A single-rate conditional bound needs the same source and
            // path checks as the high-rate boundary scan, also on replay.
            // At 10,000 tips 1,536 patterns fit both the 8 GiB projection
            // bank and the 256 MiB source scale cache, including padding.
            if((clade || check_sequence) && substitution.states==4 && finite_midpoints &&
               seq.pattern_count()<=1536 &&
               (options.spr_scoring_workers==8 || detail::wide_spr_panel(options.spr_scoring_workers)) &&
               !detail::CpuBudget::cpu_limited() &&
               std::min(*size,options.max_evaluations-result.evaluations)>=960'000 &&
               std::ranges::max(seq.current_substitution().rates)>100.) {
                try {
                    if(clade || detail::SprClade::supported(current,seq.current_substitution(),*size,&*batch))
                        batch->enable_dna_panel_reuse();
                } catch(const std::bad_alloc&) {} // Keep ordinary lossless ranking.
                if(stop_cpu()) return false;
            }
            // Amortize the dense target pass across at least three clade
            // panels. The other eligible use is a fully funded lossless
            // scan ranking impossible reconciliations by sequence alone.
            if((clade || check_sequence) && substitution.states==20 && finite_midpoints &&
               options.max_evaluations-result.evaluations>=960'000 &&
               (clade || detail::SprClade::supported(current,substitution,*size)))
                batch->enable_lg_certificates(*size<=options.max_evaluations-result.evaluations);
            // The nontriangular neighborhood stream already supplies each
            // reconciliation score. Only tighten the sequence ceiling here.
            // Biological extinction starts at zero and stays zero without loss.
            if(ahead && screen_large && large && large_dtl && substitution.states==20 &&
               (options.spr_scoring_workers==8 || detail::wide_spr_panel(options.spr_scoring_workers)) &&
               std::ranges::any_of(large_dtl->biological_extinction(),[](double e){return e>0.;})) {
                // If the LG projections cannot be certified, resume the
                // profiled scan before either DTL or search cursor advances.
                const bool enabled=batch->enable_transfer_lg_screen(!can_refit && !keep_ranked && !rescore);
                if(profiled_zero && !enabled) ahead.reset();
                if(stop_cpu()) return false;
            }
            bool native_lg_panel=false;
            if(screen_large && large && large_dtl && batch && large_broad_spr && model.eta==0. &&
               detail::large_spr_r4(substitution,spec,false) && options.optimize_branches &&
               !rescore && !adaptive && !zero_edges && !clade && std::isfinite(best.score.objective) &&
               std::fegetround()==FE_TONEAREST) {
                try {native_lg_panel=seq.backend()=="aioi-native-double-shared";}
                catch(const std::bad_alloc&) {} // A backend name copy is optional.
            }
            std::vector<double> readout_floors;
            detail::SprIntervals intervals;
            std::vector<SprMove> panel;
            std::vector<std::optional<ReconciliationScore>> fixed_scores;
            std::vector<std::optional<double>> screened;
            // Lossless panels can skip whole runs. Only finite scores
            // occupy storage, in increasing order of their panel index.
            std::vector<std::pair<std::size_t,ReconciliationScore>> finite_scores;
            std::size_t readout=0,next_score=0;
            // A short final cut uses direct reconciliation. Test the same
            // evaluation budget at cut entry on both cursors, even across panels.
            NodeId previous_cut=current.root;
            const auto funded_cut=[&](NodeId cut,std::size_t left) {
                if(cut==previous_cut) return true;
                if(left<current.nodes.size()/64) return false;
                previous_cut=cut;
                return true;
            };
            const auto filter_panel=[&](std::vector<double>& floors) {
                auto values=can_screen && zero_edges && !rescore ?
                    batch->filter_zero_edges(panel,std::move(floors),*zero_edges,result.score.sequence) :
                    batch->filter(panel,floors);
                if(!values) {stop_cpu();return false;}
                result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,batch->workers_used());
                if(clade) {
                    if(values->size()!=panel.size()) throw Error(ExitCode::numerical,"Short clade SPR readout");
                    for(std::size_t i=0;i<panel.size();++i) {
                        const auto& value=(*values)[i];
                        if(!value && !std::isfinite(floors[i]))
                            throw Error(ExitCode::numerical,"Dropped protected SPR placement");
                        // A nonfinite midpoint needs ordinary re-evaluation.
                        // Discard all speculative decisions in this panel.
                        if(value && !std::isfinite(*value)) return false;
                    }
                }
                screened=std::move(*values);
                return true;
            };
            const auto fetch=[&]() {
                intervals={};
                panel.clear();fixed_scores.clear();finite_scores.clear();readout=next_score=0;
                std::vector<double> local_floors;
                auto& floors=native_lg_panel?readout_floors:local_floors;
                floors.clear();
                bool ready=true;
                for(unsigned k=0;k<3;++k)
                    if (spr_prefixes[k].size()<shortlist_limits[k]) ready=false;
                const auto prior=eta_regularization(model.eta,model.eta_penalty,model.eta_precision,model.eta_center);
                const auto remaining=std::min(*size-ordinal,options.max_evaluations-result.evaluations);
                if(clade) {
                    // Fill the real heaps before taking a snapshot. Keep both
                    // the original recheck band and a refitted incumbent safe.
                    const bool seed=compact_ranked && !ready;
                    constexpr std::size_t panel_size=320'000;
                    const auto limit=std::min<std::size_t>(remaining,seed?1024:panel_size);
                    detail::SprClade screen{std::min(original_score,best.score.objective),prior};
                    if(compact_ranked && !seed) {
                        auto& ranks=screen.ranks.emplace();
                        for(unsigned k=0;k<3;++k)
                            ranks[k]=detail::candidate_component(spr_prefixes[k].front().score,k);
                    }
                    // Only guarded positive DNA needs the interval path.
                    // Zero edges and ordinary rate panels keep their filters.
                    if(!seed && limit>=150'000 && std::ranges::max(seq.current_substitution().rates)>100. &&
                       seq.pattern_count()<=8192 && seq.pattern_count()<=(64ull<<20)/current.nodes.size()) {
                        std::vector<std::size_t> required;
                        const auto start=streamed_spr_prefix+ordinal;
                        if(compact_ranked) for(auto id:exploratory_ordinals)
                            if(id>=start && id-start<limit) required.push_back(id-start);
                        for(auto it=fitted;it!=fitted_spr.end() && it->first-ordinal<limit;++it)
                            required.push_back(it->first-ordinal);
                        if(!screen.intervals(*ahead,*clade,current.root,limit,intervals,std::move(required)) ||
                           !batch->filter_intervals(intervals)) return false;
                        result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,batch->workers_used());
                        return true;
                    }
                    if(!detail::SprClade::append(*ahead,panel,limit)) {stop_cpu();return false;}
                    if(seed) floors.assign(limit,-INFINITY);
                    else {
                        // Limit extra queries to full ranked DNA panels.
                        // Masked trees require the fixed walk's endpoint checks.
                        const bool hierarchical=compact_ranked && limit==panel_size &&
                            seq.current_substitution().states==4 && clade_protected.empty();
                        const bool complete=hierarchical
                            ? detail::CladeHierarchy{}.floors(screen,*clade,panel,floors)
                            : screen.floors(*clade,panel,floors,clade_protected,
                                            seq.current_substitution().states==20);
                        if(!complete) {stop_cpu();return false;}
                        if(compact_ranked)
                            detail::SprClade::protect(floors,ordinal,streamed_spr_prefix,
                                                      exploratory_ordinals,fitted,fitted_spr.end());
                    }
                    return filter_panel(floors);
                }
                const bool finite_ranks=check_sequence && ready &&
                    std::isfinite(spr_prefixes[0].front().score.objective) &&
                    std::isfinite(spr_prefixes[1].front().score.sequence) &&
                    std::isfinite(spr_prefixes[2].front().score.reconciliation);
                // Once the three shortlists are finite, each batch can
                // amortize setup across more targets for the same cut.
                const auto width=finite_ranks && taxa>=8192 && options.spr_scoring_workers>=8 ?
                    std::size_t{480000} : (screen_large || check_sequence ? std::size_t{160000} : std::size_t{32768});
                // Seed all three heaps before amortizing the guarded
                // residual and scale passes over wider cut panels.
                const std::size_t panel_width=guarded ? (ready ? 131072 : 8192) : width;
                const auto limit=std::min(panel_width,remaining);
                // This cursor only supplies endpoints. The DTL stream
                // has its own cursor and checks every (cut, target) in
                // order. Keep the charged replay cursor independent.
                const bool bulk=screen_large && large && !check_sequence;
                const bool buffered=bulk || profiled_x1;
                if(finite_ranks || buffered) {
                    panel.reserve(limit);
                    floors.reserve(limit);
                }
                if(buffered) fixed_scores.reserve(limit);
                // Only the search cursor may charge generated placements.
                if(profiled_x1 && !detail::SprClade::append(*ahead,panel,limit)) {stop_cpu();return false;}
                // Keep the original recheck band and the inherited eta prior.
                // Eta-zero replay must also protect a lower refitted incumbent.
                const bool rounded_bounds=guarded_x1 || profiled_zero || x1_dna;
                detail::SprClade bounds{profiled_zero?std::min(original_score,best.score.objective):original_score,prior};
                if(rounded_bounds && compact_ranked && ready)
                    bounds.ranks=std::array{spr_prefixes[0].front().score.objective,
                        spr_prefixes[1].front().score.sequence,spr_prefixes[2].front().score.reconciliation};
                // Match the unfiltered DTL refill width even at the end of a
                // fully funded neighborhood. The cursor handles short tails.
                const auto allowance=profiled_zero?options.max_evaluations-result.evaluations:remaining;
                if(x1_dna) {
                    // Only the canonical cursor charges candidates. Give each
                    // graft the ordinary remaining budget, even on a short cut.
                    if(!detail::SprClade::append(*ahead,panel,limit)) {stop_cpu();return false;}
                    fixed_scores.reserve(limit);
                    floors.assign(limit,-INFINITY);
                    for(std::size_t i=0;i<limit;++i) {
                        const auto m=panel[i];
                        auto rec=grafts->score(m.pruned,m.target,options.max_evaluations-result.evaluations-i);
                        if(!rec) {stop_cpu();return false;}
                        if(bounds.ranks) floors[i]=bounds.floor(rec->log_likelihood);
                        fixed_scores.push_back(rec);
                    }
                    detail::SprClade::protect(floors,ordinal,streamed_spr_prefix,
                                              exploratory_ordinals,fitted,fitted_spr.end());
                    return filter_panel(floors);
                }
                while(floors.size()<limit) {
                    if(stop_cpu()) return false;
                    if(finite_ranks) {
                        // Species-disjoint runs need only endpoints. Protect
                        // the original exploratory indices even inside a run.
                        const auto begin=ordinal+panel.size()+streamed_spr_prefix;
                        const auto n=ahead->append_deferred(std::min<std::size_t>(1024,limit-panel.size()),support,panel);
                        if(n) {
                            floors.insert(floors.end(),n,spr_prefixes[1].front().score.sequence-1.e-5);
                            for(auto id:exploratory_ordinals)
                                if(id>=begin && id-begin<n)
                                    floors[floors.size()-n+(id-begin)]=-std::numeric_limits<double>::infinity();
                            continue;
                        }
                    }
                    const auto slot=floors.size();
                    SprMove m;
                    if(buffered) {
                        // Only read ahead within the existing panel. Score
                        // and poll the budget at the original positions.
                        if(slot==panel.size() &&
                           !ahead->append_deferred(std::min<std::size_t>(256,limit-slot),{},panel)) break;
                        m=panel[slot];
                    } else {
                        if(!ahead->next_deferred()) break;
                        m=ahead->move();
                    }
                    std::optional<ReconciliationScore> rec;
                    bool impossible=false;
                    if(check_sequence) {
                        // An overlapping pair can have a finite single-state
                        // score. Compute it once for both ranking and readout.
                        impossible=disjoint(m);
                        if(!impossible) {
                            rec=exact_support->score(ahead->view());
                            impossible=rec && rec->log_likelihood==-std::numeric_limits<double>::infinity();
                        }
                    } else if(profiled_x1) {
                        const auto left=options.max_evaluations-result.evaluations-slot;
                        if(funded_cut(m.pruned,left)) rec=grafts->score(m.pruned,m.target,left);
                        if(!rec && stop_cpu()) return false;
                    } else {
                        rec=bulk ? large->next(m,allowance-slot) : grafts->score(m.pruned,m.target,remaining-slot);
                        // A disabled large workspace leaves the floor open
                        // for the ordinary reconciliation on readout.
                        if(!rec && (stop_cpu() || !screen_large)) return false;
                    }
                    const auto index=ordinal+slot+streamed_spr_prefix;
                    double floor=-std::numeric_limits<double>::infinity();
                    if(rounded_bounds) {
                        if(rec && (x1_protected.empty() || (!x1_protected[m.pruned] && !x1_protected[m.target])) &&
                           (!compact_ranked || (ready &&
                           std::ranges::find(exploratory_ordinals,index)==exploratory_ordinals.end())))
                            floor=bounds.floor(rec->log_likelihood);
                    } else if(impossible && finite_ranks &&
                       std::ranges::find(exploratory_ordinals,index)==exploratory_ordinals.end())
                        floor=spr_prefixes[1].front().score.sequence-1.e-5;
                    else if(!compact_ranked && rec && std::isfinite(rec->log_likelihood))
                        floor=original_score-prior-rec->log_likelihood-1.e-5;
                    else if(ready && rec && std::isfinite(rec->log_likelihood) &&
                       rec->log_likelihood<spr_prefixes[2].front().score.reconciliation-1.e-6 &&
                       std::ranges::find(exploratory_ordinals,index)==exploratory_ordinals.end()) {
                        // To prune, lose on all three rankings and stay clear
                        // of the ordinary recheck band and the batch threshold.
                        const auto joint=std::min(original_score,spr_prefixes[0].front().score.objective);
                        floor=std::min(spr_prefixes[1].front().score.sequence,
                                       joint-prior-rec->log_likelihood)-1.e-5;
                    }
                    if(!check_sequence) fixed_scores.push_back(rec);
                    else if(rec && std::isfinite(rec->log_likelihood))
                        finite_scores.emplace_back(slot,*rec);
                    if(!buffered) panel.push_back(m);
                    floors.push_back(floor);
                }
                if(screen_large && large)
                    result.spr_scoring_workers_used=std::max(result.spr_scoring_workers_used,large->workers_used());
                if(profiled_zero && rescore)
                    detail::SprClade::protect(floors,ordinal,streamed_spr_prefix,
                                              exploratory_ordinals,fitted,fitted_spr.end());
                return filter_panel(floors);
            };
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__ == 13 && defined(AIOI_ARM_ORDERED_RELEASE) && !defined(__FAST_MATH__)
            bool spr_scale_source_prepared=false;
#endif
            // Known zeros still advance both cursors and consume one
            // evaluation, without materializing a tree at either cursor.
            while((lossless || ahead) ? candidates.next_deferred() : candidates.next()) {
                if(track_work&&!size) work.observe(candidates.completed_prune_entries());
                const auto move=candidates.move();
                // A near-empty final cut costs a full per-target reverse pass.
                // Keep the ordinary scorer for a short remaining budget.
                if(!radius && !ahead && grafts && taxa>=8192 && model.eta>0 &&
                   !funded_cut(move.pruned,options.max_evaluations-result.evaluations)) grafts.reset();
                if(filter && (move.pruned+move.target)%16 &&
                   nearby_scores[move.pruned][direction(move)]<original_score-2.) {
                    if(stop_cpu()) return false;
                    continue;
                }
                JointScore score;
                if(!rescore) ++result.topology_candidates;
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__ == 13 && defined(AIOI_ARM_ORDERED_RELEASE) && !defined(__FAST_MATH__)
                if(!spr_scale_source_prepared) {
                    // SPR and NNI use the same immutable source scale layout.
                    seq.prepare_nni_scale_order(current,candidates.view());
                    spr_scale_source_prepared=true;
                }
#endif
                if(lossless && !sparse_left) {
                    if(next_possible!=possible.size())
                        throw Error(ExitCode::numerical,"Unrestricted SPR feasibility cursor lost a placement");
                    if(!prepare_sparse()) return false;
                    if(lossless && !sparse_left && result.evaluations<options.max_evaluations)
                        throw Error(ExitCode::numerical,"Unrestricted SPR feasibility cursor ended early");
                }
                bool from_panel=ahead && result.evaluations<options.max_evaluations;
                if(from_panel && readout==(intervals.size?intervals.size:panel.size())) {
                    const auto charged_cut=previous_cut;
                    const bool recoverable=clade || guarded || profiled_x1;
                    bool complete=false;
                    try {
                        complete=fetch();
                        if(!complete && (!clade || stop_cpu())) return false;
                    } catch(const std::bad_alloc&) {
                        if(!recoverable) throw;
                    } catch(const std::system_error& e) {
                        if(!recoverable || e.code()!=std::errc::resource_unavailable_try_again) throw;
                    }
                    // Only lookahead has advanced. Rebuild any partially filled
                    // sequence workspace before resuming at this same move.
                    if(!complete) {
                        if(profiled_x1 && stop_cpu()) return false;
                        clade.reset();
                        intervals={};
                        ahead.reset();
                        batch.reset();
                        // Both X1 paths can have a completed prefix of grafts.
                        // Keep the matching moves for ordered retry.
                        if((!x1_dna && !profiled_x1) || fixed_scores.empty()) {
                            std::vector<SprMove>().swap(panel);
                            if(guarded || profiled_x1) std::vector<std::optional<ReconciliationScore>>().swap(fixed_scores);
                        }
                        if(guarded && zero_edges) zero_edges.emplace(current,seq.compressed_patterns());
                        detail::SprSequenceLikelihood::Filtered().swap(screened);
                        if(profiled_x1) {
                            // Restore cut funding at the charged cursor, including
                            // direct-score slots on a short final cut.
                            previous_cut=charged_cut;
                            if(!funded_cut(move.pruned,options.max_evaluations-result.evaluations)) grafts.reset();
                            // Keep the ordinary site blocks without relaunching
                            // a team that may just have failed to start.
                            batch.emplace(current,seq.compressed_patterns(),substitution,radius,1);
                        } else {
                            // Below 500 tips the moved X1 graft workspace can
                            // have been the only reason for making this batch.
                            make_batch(x1_dna);
                        }
                        from_panel=false;
                    }
                }
                const bool retry_graft=(x1_dna || profiled_x1) && !from_panel && readout<fixed_scores.size();
                const detail::SprIntervals::Hit* hit=nullptr;
                if(from_panel && intervals.size) {
                    if(next_score<intervals.hits.size() && intervals.hits[next_score].offset==readout) {
                        hit=&intervals.hits[next_score++];
                        if(hit->cut!=move.pruned || hit->target!=move.target)
                            throw Error(ExitCode::numerical,"SPR interval cursor mismatch");
                    } else if(fitted!=fitted_spr.end() && fitted->first==ordinal)
                        throw Error(ExitCode::numerical,"Lost fitted SPR placement");
                } else if(from_panel || retry_graft) {
                    if(readout>=panel.size() || panel[readout].pruned!=move.pruned || panel[readout].target!=move.target)
                        throw Error(ExitCode::numerical,"SPR block cursor mismatch");
                }
                // The bound covers inherited branches only. Preserve each
                // refined placement at its original position on replay.
                if(fitted!=fitted_spr.end() && fitted->first==ordinal) {
                    if(from_panel) ++readout;
                    else if(large && result.evaluations<options.max_evaluations) {
                        large->next(move,options.max_evaluations-result.evaluations);
                        if(stop_cpu()) return false;
                    }
                    auto& candidate=fitted->second;
                    if(!evaluate(view(candidate),candidate.score)) return false;
                    candidate.eta=model.eta;retain(candidate);
                    rank_streamed({ordinal++,move,candidate.score});
                    ++fitted;
                    work.advance();
                    continue;
                }
                if(from_panel) {
                    const auto i=readout++;
                    if(intervals.size?!hit:!screened[i]) {
                        if(stop_cpu()) return false;
                        // Positions rejected by the sequence ceiling
                        // have no tree view. Advance the replay cursor
                        // over their run, retaining frequent budget polls.
                        const auto end=intervals.size ?
                            (next_score<intervals.hits.size()?intervals.hits[next_score].offset:intervals.size) :
                            screened.size();
                        auto limit=std::min<std::size_t>(1024,end-i);
                        if(fitted!=fitted_spr.end()) limit=std::min(limit,fitted->first-ordinal);
                        std::size_t count=intervals.size?limit:1;
                        while(count<limit && !screened[i+count]) ++count;
                        if(count>1 && (intervals.size?detail::SprClade::advance(candidates,*clade,count-1):
                                      candidates.skip_deferred(count-1))!=count-1)
                            throw Error(ExitCode::numerical,"Unrestricted SPR screening run ended early");
                        result.evaluations+=count;
                        if(!rescore) result.topology_candidates+=count-1;
                        ordinal+=count;
                        readout+=count-1;
                        timing_count(TimingCounter::spr_dominated_bounds,count);
                        if(track_work) work.observe((rescore?streamed_spr_prefix:0)+result.evaluations-scan_start);
                        progress_poll();
                        continue;
                    }
                    const auto view=candidates.view();
                    const ReconciliationScore* recon=nullptr;
                    if(check_sequence) {
                        while(next_score<finite_scores.size() && finite_scores[next_score].first<i) ++next_score;
                        if(next_score<finite_scores.size() && finite_scores[next_score].first==i)
                            recon=&finite_scores[next_score++].second;
                    } else if(!clade && fixed_scores[i] && std::isfinite(fixed_scores[i]->log_likelihood)) {
                        recon=&*fixed_scores[i];
                    }
                    const auto* midpoint=hit?&hit->score:&*screened[i];
                    if(native_lg_panel && !intervals.size && !hit && recon &&
                       detail::can_check_native_lg_conflict(*midpoint,readout_floors[i]) &&
                       detail::native_lg_conflict(current,view.tree(),seq.compressed_patterns(),move)) {
                        // Preserve the nonfinite flag and the ordinary joint
                        // charge. A proven zero cannot contend with the incumbent.
                        finite_midpoints=false;
                        if(!evaluate(view.tree(),score,&view,midpoint,recon)) return false;
                    } else if(!evaluate_placement(view,score,midpoint,recon,&move)) return false;
                    if(!compact_ranked) ++ordinal;
                } else if(lossless && sparse_left) {
                    --sparse_left;
                    if(next_possible<possible.size() && possible[next_possible].pruned==move.pruned &&
                       possible[next_possible].target==move.target) {
                        const auto view=candidates.view();
                        const auto rec=exact_support->score(view);
                        if(!evaluate_placement(view,score,&sparse_scores[next_possible++],
                            rec && std::isfinite(rec->log_likelihood)?&*rec:nullptr)) return false;
                    } else {
                        // No rank list consumes this impossible placement.
                        // Its deferred tree stays unmaterialized on both cursors.
                        const auto remaining=next_possible<positions.size() ?
                            positions[next_possible]-result.evaluations-1 : sparse_left;
                        const auto extra=std::min<std::size_t>(1023,remaining);
                        if(!charge_impossible(score,1+extra)) return false;
                        if(candidates.skip_deferred(extra)!=extra)
                            throw Error(ExitCode::numerical,"Unrestricted SPR zero run ended early");
                        sparse_left-=extra;
                        result.topology_candidates+=extra;
                        if(track_work&&size) work.observe(result.evaluations-scan_start);
                        continue;
                    }
                } else if(direct_lossless && result.evaluations<options.max_evaluations &&
                          !detail::CpuBudget::expired() && direct_lossless->zero_lossless_spr(candidates.view(),model.eta)) {
                    if(!charge_impossible(score)) return false;
                } else if(!use_batches) {
                    // An explicit memory plan can require the ordinary
                    // tree path during rescoring.
                    if(!evaluate(candidates.tree(),score)) return false;
                } else {
                    if(pending_dna_replay) {
                        prepare_ranked_replay(candidates,has_placements,batch,grafts);
                        pending_dna_replay=false;
                    }
                    detail::SprBoundary* shared=nullptr;
                    if(boundary) {
                        // Fixed scans need no ordinal heap. Every unfiltered
                        // proposal (including a fitted one) costs one evaluation.
                        const auto position=result.evaluations-scan_start;
                        const auto end=fitted==fitted_spr.end()?*size:fitted->first;
                        const auto left=std::min(end-position,options.max_evaluations-result.evaluations);
                        if(boundary->prepare(candidates,left)) shared=boundary.get();
                        else if(stop_cpu()) return false;
                    }
                    const auto* prepared=retry_graft?&fixed_scores[readout++]:nullptr;
                    if(!evaluate_spr(candidates.view(),move,score,batch,grafts.get(),parallel.get(),
                                     large?&*large:nullptr,shared,prepared)) return false;
                }
                if(learn) {
                    auto& seen=nearby_scores[move.pruned][direction(move)];
                    if(score.objective>seen) seen=score.objective;
                }
                Candidate candidate{score,model.eta,"spr",move};
                retain(candidate,&candidates.tree());
                // Ranking is consumed only after a complete neighborhood.
                if(compact_ranked) {
                    const RankedPlacement item{ordinal++,move,score};
                    rank_streamed(item);
                    if(greedy_batch && score.objective>original_score+1e-8)
                        improving_spr.push_back({move,score.objective});
                    if(next_exploratory<exploratory_ordinals.size() &&
                       streamed_spr_prefix+item.ordinal==exploratory_ordinals[next_exploratory]) {
                        spr_required.push_back(item);
                        ++next_exploratory;
                    }
                } else if(keep_ranked) ranked.push_back(std::move(candidate));
                if(track_work&&size) {
                    if(rescore) work.advance();
                    else work.advance_candidate(score);
                }
            }
            if(compact_ranked) {
                if(ordinal!=*streamed_spr_total || fitted!=fitted_spr.end())
                    throw Error(ExitCode::numerical,"Streamed SPR size changed during ranking");
                restore_ranked(fitted_spr);
            }
            return true;
        };
        auto visit_streamed_exploration=[&](auto&& add) {
            const auto total=streamed_spr_prefix+*streamed_spr_total;
            for(std::size_t i=0;i<4 && i<total;++i) {
                const auto ordinal=i*total/4;
                if(ordinal<streamed_spr_prefix) add(ordinal);
                else {
                    const auto local=ordinal-streamed_spr_prefix;
                    const auto retained=std::lower_bound(retained_spr_ordinals.begin(),retained_spr_ordinals.end(),local);
                    if(retained==retained_spr_ordinals.end()||*retained!=local)
                        throw Error(ExitCode::numerical,"Missing streamed SPR exploration candidate");
                    add(streamed_spr_prefix+std::distance(retained_spr_ordinals.begin(),retained));
                }
            }
        };
        auto recheck_spr_shortlist=[&](std::size_t joint_count,std::size_t component_count,bool exploratory) {
            if(!recheck_small_spr_ranks || !ranked_spr_radius || ranked.empty()) return true;
            // Such scores are close enough to nominate a proposal, but an
            // attachment tie must be resolved with the ordinary arithmetic
            // before it can change the sequence of local branch refinements.
            std::vector<std::size_t> indices(ranked.size());
            std::vector<bool> selected(ranked.size());
            for(unsigned criterion=0;criterion<3;++criterion) {
                const auto count=std::min(ranked.size(),criterion==0 ? joint_count : component_count);
                if(!count) continue;
                detail::candidate_score_prefix(indices,ranked,criterion,count);
                const double threshold=detail::candidate_component(ranked[indices[count-1]].score,criterion)-tie_tolerance;
                for(std::size_t i=0;i<ranked.size();++i)
                    selected[i]=selected[i] || detail::candidate_component(ranked[i].score,criterion)>=threshold;
            }
            if(exploratory && streamed_spr_total)
                visit_streamed_exploration([&](std::size_t index){selected[index]=true;});
            else if(exploratory)
                for(std::size_t i=0;i<4 && i<ranked.size();++i) selected[i*ranked.size()/4]=true;
            SprCandidates replay(current,*ranked_spr_radius);
            std::optional<NniCandidates> nni;
            for(std::size_t i=0;i<ranked.size();++i) {
                if(!selected[i]) continue;
                auto& candidate=ranked[i];
                // The first entries in the mixed shortlist can be NNIs.
                // Resolve those ties with the same ordinary arithmetic.
                if(const auto* m=std::get_if<NniMove>(&candidate.source); small_nni && m) {
                    if(!nni) nni.emplace(current);
                    do {
                        if(stop_cpu()) return false;
                        if(!nni->next()) throw Error(ExitCode::numerical,"NNI shortlist cursor mismatch");
                    } while(nni->move().child!=m->child || nni->move().which!=m->which);
                    candidate.score.sequence=seq.evaluate(nni->view());
                    candidate.score.update_objective();
                    continue;
                }
                const auto* move=std::get_if<SprMove>(&candidate.source);
                if(!move) continue;
                do {
                    if(stop_cpu()) return false;
                    if(!replay.next()) throw Error(ExitCode::numerical,"SPR shortlist move missing from its source scan");
                } while(replay.move().pruned!=move->pruned || replay.move().target!=move->target);
                const auto placement=replay.view();
                candidate.score.sequence=seq.evaluate(placement);
                if(model.reconciliation) {
                    const auto exact=model.reconciliation->evaluate(placement,candidate.eta);
                    candidate.score.reconciliation=exact.log_likelihood;
                    candidate.score.ascertainment_correction=exact.log_ascertainment_correction;
                }
                candidate.score.update_objective();
            }
            return true;
        };
        if(!scan_nni()) {commit();return result;}
        const bool greedy_spr=adaptive&&options.spr_batching;
        // Fixed branches give SPR and NNI comparable scores in this
        // round. Let the best single move decide whether to form a group.
        const bool fixed_spr=batch_fixed && options.topology_moves=="spr";
        if(fixed_spr) {
            if(!scan_spr(options.spr_radius,false,false)) {commit();return result;}
            ++result.completed_neighborhoods;
        }
        const bool group_fixed=batch_fixed && (!fixed_spr || best.action=="nni");
        if(group_fixed || (!(greedy_spr&&unrestricted_round)&&options.nni_batching&&fit_free_rate&&options.optimize_branches&&options.stream_nni&&
           options.topology_moves=="spr"&&!options.mad_rooting&&!model.local_msc)) {
            struct LocalNniFit {
                NniMove move;
                std::size_t index;
                JointScore score;
                std::vector<std::pair<NodeId,double>> lengths;
            };
            std::vector<LocalNniFit> refined;
            if(options.nni_prefit) {
                ProgressPhase prefit_phase("nni_candidate_prefit");
                std::vector<std::size_t> top(ranked.size());
                std::iota(top.begin(),top.end(),0);
                const auto count=std::min<std::size_t>(top.size(),8);
                detail::candidate_score_prefix(top,ranked,0,count);
                for(std::size_t j=0;j<count;++j) {
                    const auto k=top[j];
                    const auto& candidate=ranked[k];
                    const auto move=std::get<NniMove>(candidate.source);
                    Tree tree=current;
                    apply_nni(tree,move);
                    JointScore score=candidate.score;
                    const auto parent=*tree.nodes[move.child].parent;
                    const auto& siblings=tree.nodes[parent].children;
                    const auto sibling=siblings[siblings[0]==move.child?1:0];
                    auto complete=optimize(tree,score,{move.child},1);
                    std::vector<NodeId> edges{move.child};
                    // Spend the other four fits on candidates close to the incumbent.
                    if(complete && score.objective>=original_score-1.) {
                        const auto& child=tree.nodes[move.child];
                        for(auto x:{parent,sibling,child.children[0],child.children[1]})
                            if(x!=tree.root) edges.push_back(x);
                        complete=optimize(tree,score,edges,1);
                    }
                    Candidate good{score,candidate.eta,"nni",move};
                    retain(good,&tree);
                    if(!complete) {commit();return result;}
                    LocalNniFit result{move,k,score,{}};
                    for(auto edge:edges) if(tree.nodes[edge].length!=current.nodes[edge].length)
                        result.lengths.emplace_back(edge,tree.nodes[edge].length.value_or(.1));
                    refined.push_back(std::move(result));
                }
            }
            std::vector<std::pair<double,NniMove>> improving;
            for(std::size_t j=0;j<ranked.size();++j) {
                const auto found=std::find_if(refined.begin(),refined.end(),[&](const auto& x){return x.index==j;});
                const auto& candidate=ranked[j];
                const double value=found==refined.end()?candidate.score.objective:found->score.objective;
                if(value>original_score+1e-8)
                    improving.emplace_back(value,std::get<NniMove>(candidate.source));
            }
            auto moves=disjoint_nnis(current,improving);
            while(moves.size()>=2) {
                Tree combined=current;
                for(const auto& move:moves) {
                    apply_nni(combined,move);
                    const auto fitted=std::find_if(refined.begin(),refined.end(),[&](const auto& x) {
                        return x.move.child==move.child && x.move.which==move.which;
                    });
                    if(fitted!=refined.end())
                        for(const auto& [edge,length]:fitted->lengths) combined.nodes[edge].length=length;
                }
                JointScore score;
                ++result.topology_candidates;
                if(!evaluate(combined,score)) {commit();return result;}
                if(score.objective>best.score.objective+1e-8) {
                    result.tree=std::move(combined);
                    result.score=score;
                    ++result.accepted_moves;
                    trace("nni-batch",moves.size());
                    break;
                }
                moves.resize(moves.size()/2);
            }
            if(moves.size()>=2) {
                if(!refit_after_move()) return result;
                finish_improving_round(round_start_evaluations,original_score);
                continue;
            }
        }
        // Fixed NNI scores only serve the attempted group.
        if(batch_fixed) ranked.clear();
        bool completed_neighborhood=true;
        if(options.topology_moves=="spr" && !fixed_spr) {
            const bool local_round=expand_on_stall&&!unrestricted_round;
            const bool staged=!expand_on_stall&&options.spr_staging && options.stream_spr && fit_free_rate && options.optimize_branches &&
                (options.spr_radius==0 || options.spr_radius>=4) &&
                !options.mad_rooting && !model.local_msc;
            bool short_gain=false;
            if(staged) {
                first.resize(current.nodes.size());last.resize(current.nodes.size());
                std::size_t cursor=0;
                std::vector<NodeId> pending{current.root};
                while(!pending.empty()) {
                    const auto id=pending.back();pending.pop_back();
                    first[id]=cursor++;
                    for(const auto c:current.nodes[id].children) pending.push_back(c);
                }
                for(const auto id:postorder(current)) {
                    last[id]=first[id]+1;
                    for(const auto c:current.nodes[id].children) last[id]=std::max(last[id],last[c]);
                }
                const double unobserved=-std::numeric_limits<double>::infinity();
                nearby_scores.assign(current.nodes.size(),DirectionScores{unobserved,unobserved});
                if(!scan_spr(2,true,false)) {commit();return result;}
                short_gain=best.score.objective>original_score+1e-8 && best.action=="spr";
                if(!short_gain) {
                    ranked.erase(std::remove_if(ranked.begin(),ranked.end(),[](const Candidate& entry) {
                        return std::holds_alternative<SprMove>(entry.source);
                    }),ranked.end());
                    // Directions with no local sample remain eligible.
                    for(auto& pair:nearby_scores) for(double& value:pair)
                        if(!std::isfinite(value)) value=original_score;
                    if(!scan_spr(4,false,true)) {commit();return result;}
                    short_gain=best.score.objective>original_score+1e-8 && best.action=="spr";
                }
            }
            if(!short_gain) {
                if(staged) ranked.erase(std::remove_if(ranked.begin(),ranked.end(),[](const Candidate& entry) {
                    return std::holds_alternative<SprMove>(entry.source);
                }),ranked.end());
                if(!scan_spr(local_round?4:options.spr_radius,false,false)) {commit();return result;}
            }
            completed_neighborhood=!short_gain&&!local_round;
        }
        // A later model or branch refit invalidates the source score.
        zero_edges.reset();
        if(completed_neighborhood && !fixed_spr) ++result.completed_neighborhoods;
        scanned_unrestricted=unrestricted_round&&completed_neighborhood;
        if(options.spr_batching && options.topology_moves=="spr" && (options.spr_radius>0||greedy_spr) &&
           fit_free_rate && options.optimize_branches && !options.mad_rooting && !model.local_msc) {
            ProgressPhase batching_phase("spr_batching");
            if(!streamed_spr_total) for(const auto& candidate:ranked)
                if(const auto* move=std::get_if<SprMove>(&candidate.source);
                   move && candidate.score.objective>original_score+1e-8)
                    improving_spr.push_back({*move,candidate.score.objective});
            std::stable_sort(improving_spr.begin(),improving_spr.end(),[](const auto& a,const auto& b) {
                return a.score>b.score;
            });
            std::vector<bool> used(current.nodes.size());
            if(greedy_spr) {
                Tree combined=current;
                JointScore combined_score=result.score;
                unsigned accepted=0,tested=0;
                // Accepted additions strictly increase the group's objective.
                // Keep the last verified tree, including on a budget interruption.
                auto retain_group=[&] {
                    if(accepted>=2&&combined_score.objective>best.score.objective+1e-8)
                        best={std::move(combined),combined_score,"spr-batch",model.eta,accepted};
                };
                for(const auto& proposal:improving_spr) {
                    const auto move=proposal.move;
                    const auto u=move.pruned,w=move.target,p=*current.nodes[u].parent;
                    const auto& children=current.nodes[p].children;
                    const auto sibling=children[children[0]==u?1:0];
                    const std::array<NodeId,6> endpoints={u,p,*current.nodes[p].parent,sibling,w,*current.nodes[w].parent};
                    if(std::any_of(endpoints.begin(),endpoints.end(),[&](auto id){return used[id];})) continue;
                    // An earlier cut can move a whole untouched clade. Check
                    // ancestry on the current combined tree before regrafting.
                    bool descendant=false;
                    for(auto id=std::optional<NodeId>{w};id;id=combined.nodes[*id].parent)
                        if(*id==u) {descendant=true;break;}
                    if(descendant) continue;
                    Tree trial=combined;apply_spr(trial,move);
                    JointScore score;++result.topology_candidates;
                    if(!evaluate(trial,score)) {retain_group();commit();return result;}
                    ++tested;
                    if(score.objective>combined_score.objective+1e-8) {
                        for(auto id:endpoints) used[id]=true;
                        combined=std::move(trial);combined_score=score;++accepted;
                    }
                    if(accepted==16||tested==64) break;
                }
                retain_group();
                if(best.group_size) {
                    commit();
                    if(!refit_after_move()) return result;
                    finish_improving_round(round_start_evaluations,original_score);
                    continue;
                }
            } else {
                std::vector<SprMove> moves;
                for(const auto& proposal:improving_spr) {
                    const auto move=proposal.move;
                    std::vector<NodeId> route;
                    auto a=*current.nodes[move.pruned].parent,b=move.target;
                    std::vector<NodeId> left,right;
                    for(auto id=std::optional<NodeId>{a};id;id=current.nodes[*id].parent) left.push_back(*id);
                    for(auto id=std::optional<NodeId>{b};id;id=current.nodes[*id].parent) right.push_back(*id);
                    while(left.size()>1 && right.size()>1 && left[left.size()-2]==right[right.size()-2]) {
                        left.pop_back();right.pop_back();
                    }
                    route=left;
                    route.insert(route.end(),right.begin(),right.end());
                    route.push_back(move.pruned);
                    const auto path_size=route.size();
                    for(std::size_t i=0;i<path_size;++i) {
                        const auto& node=current.nodes[route[i]];
                        if(node.parent) route.push_back(*node.parent);
                        route.insert(route.end(),node.children.begin(),node.children.end());
                    }
                    if(std::any_of(route.begin(),route.end(),[&](auto id){return used[id];})) continue;
                    for(const auto id:route) used[id]=true;
                    moves.push_back(move);
                    if(moves.size()==8) break;
                }
                for(;moves.size()>=2;moves.resize(moves.size()/2)) {
                    Tree combined=current;
                    for(const auto& move:moves) apply_spr(combined,move);
                    JointScore score;
                    ++result.topology_candidates;
                    if(!evaluate(combined,score)) {commit();return result;}
                    if(score.objective<=best.score.objective+1e-8) continue;
                    result.tree=std::move(combined);
                    result.score=score;
                    ++result.accepted_moves;
                    result.spr_moves+=moves.size();
                    trace("spr-batch",moves.size());
                    if(!refit_after_move()) return result;
                    finish_improving_round(round_start_evaluations,original_score);
                    break;
                }
                if(moves.size()>=2) continue;
            }
        }

        if(options.optimize_branches) {
            validate_streamed_scores();
            if(!recheck_spr_shortlist(options.candidate_refinements,std::min<std::size_t>(4,options.candidate_refinements),
                                      options.candidate_refinements!=0)) {commit();return result;}
            // Union of joint, sequence, reconciliation and evenly spaced
            // exploratory candidates; no single score discards every candidate.
            std::vector<std::size_t> selected,indices(ranked.size());
            std::iota(indices.begin(),indices.end(),0);
            auto add=[&](std::size_t id) {if(std::find(selected.begin(),selected.end(),id)==selected.end()) selected.push_back(id);};
            for(unsigned criterion=0;criterion<3;++criterion) {
                const auto count=criterion==0?options.candidate_refinements:std::min<std::size_t>(4,options.candidate_refinements);
                detail::candidate_score_prefix(indices,ranked,criterion,count);
                for(std::size_t i=0;i<std::min(count,indices.size());++i) add(indices[i]);
            }
            if(options.candidate_refinements&&model.local_msc&&!ranked.empty()) {
                std::vector<double> guide;guide.reserve(ranked.size());
                for(const auto& c:ranked) {
                    if(stop_cpu()) {commit();return result;}
                    guide.push_back(model.local_msc->rank(view(c)));
                }
                std::iota(indices.begin(),indices.end(),0);
                std::stable_sort(indices.begin(),indices.end(),[&](auto a,auto b) {
                    if(guide[a]!=guide[b]) return guide[a]>guide[b];
                    return ranked[a].score.objective>ranked[b].score.objective;
                });
                ++result.local_msc_selection_rounds;
                for(std::size_t i=0;i<std::min<std::size_t>(4,indices.size());++i) {const auto before=selected.size();add(indices[i]);result.local_msc_selected+=selected.size()>before;}
            } else if(options.candidate_refinements && streamed_spr_total) {
                visit_streamed_exploration(add);
            } else if(options.candidate_refinements) for(std::size_t i=0;i<4&&i<ranked.size();++i) add(i*ranked.size()/4);
            // The candidates share one DTL rate generation. Keep their
            // directional workspace separate from the incumbent scorer.
            std::unique_ptr<UndatedDtl> proposal_roots;
            for(auto i:selected) {
                auto& candidate=ranked[i];
                auto& refined_tree=materialize(candidate);
                if(model.reconciliation&&options.root_search!="fixed") {
                    ProgressPhase progress_phase("candidate_root_refinement");
                    RootCacheBudget cache_budget(model.reconciliation,options.root_cache);
                    RootInsideReuse reuse(model.reconciliation,refined_tree,candidate.eta);
                    const auto weights=root_weights(refined_tree);
                    RootCandidates roots(refined_tree);
                    auto table=root_table(roots,true,false,candidate.eta==0. ? &proposal_roots : nullptr);
                    if(!table && candidate.eta>0. && !weights && options.parallel_root_profiles &&
                       options.spr_scoring_workers==8 && taxa>=8192 && taxa<=16384 &&
                       !detail::CpuBudget::cpu_limited() && detail::CpuBudget::wall_remaining().value_or(300.)>120.) {
                        const auto count=roots.size();
                        const auto* backend=dynamic_cast<const UndatedDtl*>(model.reconciliation);
                        if(backend && backend->supports_positive_nni_workers() && count &&
                           *count<=options.max_evaluations-result.evaluations) {
                            TimingScope scoring(TimingPhase::root_scoring);
                            if(!proposal_roots) {
                                try {proposal_roots=backend->positive_nni_worker();}
                                catch(const std::bad_alloc&) {}
                                catch(const Error& error) {if(error.code()!=ExitCode::resource) throw;}
                            }
                            if(proposal_roots)
                                table=proposal_roots->candidate_root_likelihoods(roots,candidate.eta,
                                    options.spr_scoring_workers,&result.root_eta_workers_used);
                        }
                    }
                    if(stop_cpu()) {retain(candidate);commit();return result;}
                    std::size_t root_index=0;
                    ProgressWork work("root_edge",ProgressWork::enabled()?roots.size():std::nullopt);
                    while(roots.next()) {
                        const auto view=roots.view();const auto& t=view.tree();
                        auto s=candidate.score;double eta=candidate.eta;++result.root_candidates;
                        const bool complete=table_root_score(table,root_index,candidate.score.objective,s) ||
                            root_score(t,s,eta,false,weights,&view);
                        if(s.objective>candidate.score.objective+1e-8) {refined_tree=t;candidate.score=s;candidate.eta=eta;}
                        if(!complete) {retain(candidate);commit();return result;}
                        work.advance();
                    }
                }
                std::vector<NodeId> changed;
                for(auto id:postorder(refined_tree)) if(id!=refined_tree.root&&(refined_tree.nodes[id].parent!=current.nodes[id].parent||refined_tree.nodes[id].children!=current.nodes[id].children||refined_tree.nodes[id].length!=current.nodes[id].length)) changed.push_back(id);
                const bool complete=optimize(refined_tree,candidate.score,changed,2);retain(candidate);
                if(!complete) {commit();return result;}
            }
        }
        bool free_rate_plateau=false;
        if(can_refit&&best.score.objective<=original_score+1e-8) {
            // Finish the current tree's alternating optimization before
            // spending work on broader branch-refined topology proposals.
            const double before=result.score.objective;parameters_active=true;
            // A discrete commit takes another path through the loop. Only
            // adjacent, ordinary stall endpoints in this search can pair.
            std::optional<SubstitutionParameters> previous_fit;
            if(plateau && paired_round==result.rounds) previous_fit=plateau->parameters;
            const double initial_sequence=result.score.sequence;
            if(!fit()) return result;
            const double fitted_sequence=result.score.sequence;
            if(!all_branches(adaptive?3:8)) return result;
            const double continuous_gain=result.score.objective-before;
            if(continuous_gain>(fit_free_rate?free_rate_round_tolerance:1e-7)) {
                // Require small, sustained sequence gains in both substeps.
                // Never extrapolate across a split, a jump or a change in DTLX.
                const double sequence_gain=result.score.sequence-initial_sequence;
                if(plateau && plateau->restart->accepted && !plateau->restart->just_reanchored &&
                   continuous_gain<.01 && std::abs(sequence_gain-continuous_gain)<=1e-7 &&
                   fitted_sequence>initial_sequence+1e-8 && result.score.sequence>fitted_sequence+1e-8) {
                    if(!previous_fit || continuous_gain<.8*previous_gain || previous_gain<.8*continuous_gain) {
                        paired_round=result.rounds+1;
                        previous_gain=continuous_gain;
                    } else {
                        const double begun=detail::monotonic_seconds();
                        const bool complete=plateau->project(seq,seq.current_substitution(),result,current,
                            *previous_fit,sequence_gain,options.max_evaluations,trace);
                        plateau->restart->seconds+=detail::monotonic_seconds()-begun;
                        if(!complete) return result;
                    }
                }
                // No move improved the tree. Try two more alternating fits
                // before rebuilding a large neighborhood. Even if they stall,
                // the updated model must go through another topology search.
                if(line && continuous_gain<1.) {
                    small_local_rounds=0;
                    const double first=result.score.objective;
                    if(!fit() || !all_branches(3)) return result;
                    if(result.score.objective-first>free_rate_round_tolerance) {
                        const double second=result.score.objective;
                        const auto previous=line->parameters;
                        std::vector<double> lengths;
                        lengths.reserve(result.tree.nodes.size());
                        for(const auto& node:result.tree.nodes) lengths.push_back(node.length.value_or(0.));
                        if(!fit() || !all_branches(3)) return result;
                        if(result.score.objective-second>free_rate_round_tolerance &&
                           !line->extend(seq,result,previous,lengths,evaluate_line,accept_line)) return result;
                    }
                }
                finish_improving_round(round_start_evaluations,original_score);
                continue;
            }
            free_rate_plateau=fit_free_rate&&continuous_gain>1e-7;
            if(adaptive&&!unrestricted_round) {
                ++result.completed_rounds;
                unrestricted_round=true;small_local_rounds=0;
                trace("spr-broaden");
                continue;
            }
            // Even a flat parameter update can change another tree's score.
            // Never retain proposals scored under the previous Q or DTL rates.
            best={result.tree,result.score,"none",model.eta};
            if(streamed_spr_total) {
                ProgressPhase phase("candidate_rescoring");
                ProgressWork work("candidate",streamed_spr_prefix+*streamed_spr_total);
                recheck_small_spr_ranks=false;
                if(options.stream_nni && taxa>=4096 && nni_scoring_eligible &&
                   streamed_spr_prefix && streamed_spr_prefix<=options.max_evaluations-result.evaluations) {
                    if(!scan_nni(&work,streamed_spr_prefix)) {commit();return result;}
                } else {
                    for(std::size_t index=0;index<streamed_spr_prefix;++index) {
                        auto& c=ranked[index];
                        if(!evaluate(view(c),c.score)) {commit();return result;}
                        c.eta=model.eta;retain(c);work.advance();
                    }
                }
                for(std::size_t i=0;i<retained_spr_ordinals.size();++i) {
                    auto& candidate=ranked[streamed_spr_prefix+i];
                    if(std::holds_alternative<std::unique_ptr<Tree>>(candidate.source))
                        fitted_spr.emplace(retained_spr_ordinals[i],std::move(candidate));
                }
                ranked.resize(streamed_spr_prefix);
                invalid_streamed_score=false;
                if(!scan_spr(0,false,false,&work)) {commit();return result;}
            } else {
                ProgressPhase phase("candidate_rescoring");
                ProgressWork work("candidate",ranked.size());
                std::optional<SprCandidates> replay;
                std::optional<detail::SprSequenceLikelihood> batch;
                std::unique_ptr<detail::DtlGraftLikelihood> grafts;
                recheck_small_spr_ranks=false;
                for(auto& c:ranked) {
                    if(const auto* move=std::get_if<SprMove>(&c.source);move&&ranked_spr_radius) {
                        if(!replay) {
                            replay.emplace(current,*ranked_spr_radius);
                            auto has_placements=[&](std::size_t minimum) {
                                for(const auto& entry:ranked)
                                    if(std::holds_alternative<SprMove>(entry.source) && !--minimum) return true;
                                return false;
                            };
                            prepare_ranked_replay(*replay,has_placements,batch,grafts);
                        }
                        // Materialized candidates carry their own fitted branches or
                        // roots. Seek past those and any moves skipped by screening.
                        for(;;) {
                            if(stop_cpu()) {commit();return result;}
                            if(!replay->next()) throw Error(ExitCode::numerical,"Ranked SPR move missing from its source scan");
                            const auto next=replay->move();
                            if(next.pruned==move->pruned&&next.target==move->target) break;
                        }
                        const auto candidate=replay->view();
                        if(!evaluate_spr(candidate,*move,c.score,batch,grafts.get())) {commit();return result;}
                        c.eta=model.eta;retain(c,&candidate.tree());
                    } else {
                        if(!evaluate(view(c),c.score)) {commit();return result;}
                        c.eta=model.eta;retain(c);
                    }
                    work.advance();
                }
            }
            if(model.reconciliation&&options.root_search!="fixed") {
                RootCacheBudget cache_budget(model.reconciliation,options.root_cache);
                RootInsideReuse reuse(model.reconciliation,result.tree);
                const auto weights=root_weights(result.tree);
                ProgressPhase progress_phase("incumbent_root_scan");
                RootCandidates roots(result.tree);
                RootProfileWorkers profiles(model,options,result.tree,roots.size());
                EtaSeedWorkers seeds(parallel_root_eta && !profiles.enabled()?model.reconciliation:nullptr,result.tree,options);
                ProgressWork work("root_edge",ProgressWork::enabled()?roots.size():std::nullopt);
                while(roots.next()) {
                    auto score=result.score;double eta=model.eta;++result.root_candidates;
                    const bool complete=root_score(roots.tree(),score,eta,true,weights,nullptr,&seeds,&profiles);
                    retain_root(roots.tree(),score,eta);
                    if(!complete) {commit();return result;}
                    work.advance();
                }
            }
        }
        if(options.optimize_branches&&best.score.objective<=result.score.objective+1e-8&&!ranked.empty()) {
            // Inherited branch lengths can hide a favorable SPR. Before a
            // stall, fully refine a broader deterministic score union. This
            // is still a bounded neighborhood check, not a global certificate.
            validate_streamed_scores();
            if(!recheck_spr_shortlist(adaptive?8:32,adaptive?3:8,false)) {commit();return result;}
            std::vector<std::size_t> ids(ranked.size()),rescue;std::iota(ids.begin(),ids.end(),0);
            for(unsigned criterion=0;criterion<3;++criterion) {
                const std::size_t count=criterion==0?(adaptive?8:32):(adaptive?3:8);
                detail::candidate_score_prefix(ids,ranked,criterion,count);
                for(std::size_t j=0;j<std::min(count,ids.size());++j) if(std::find(rescue.begin(),rescue.end(),ids[j])==rescue.end()) rescue.push_back(ids[j]);
            }
            // The shortlist is final, including any earlier root or local
            // branch fits. No proposal in this pass depends on the incumbent
            // selected by another proposal. Keep all reduction on this thread.
            auto parallel_rescue=[&]() -> std::size_t {
                if(options.spr_scoring_workers<2*detail::rescue_team_size || rescue.size()<2 ||
                   options.mad_rooting || model.local_msc || MemoryBudget::current() ||
                   detail::CpuBudget::cpu_limited() || detail::CpuBudget::wall_remaining() ||
                   (model.reconciliation && typeid(*model.reconciliation)!=typeid(UndatedDtl)) ||
                   taxa<400 || taxa>10000 || current.nodes.size()!=2*taxa-1 ||
                   result.evaluations>=options.max_evaluations) return 0;
                const auto branches=current.nodes.size()-1;
                const auto affordable=(options.max_evaluations-result.evaluations)/branches/2;
                const auto width=detail::rescue_width(options.spr_scoring_workers,std::min(rescue.size(),affordable),
                    taxa,seq.pattern_count(),seq.current_substitution().states,detail::available_workspace_bytes());
                if(!width) return 0;
                std::size_t label_bytes=0;
                for(const auto& node:current.nodes) {
                    if(node.label.size()>(1u<<20)-label_bytes) return 0;
                    label_bytes+=node.label.size();
                }
                std::array<std::unique_ptr<SequenceLikelihood>,detail::max_rescue_width> lanes;
                try {
                    for(unsigned i=0;i<width;++i) {
                        lanes[i]=seq.rescue_workspace(detail::rescue_team_size);
                        if(!lanes[i]) return 0;
                    }
                } catch(const std::bad_alloc&) {return 0;}
                catch(const Error& error) {
                    if(error.code()!=ExitCode::resource) throw;
                    return 0;
                }

                auto refine=[&optimize_impl,profile=bool(TimingSession::current())](
                        SequenceLikelihood& local,Tree proposal,JointScore score,std::size_t share) {
                    TimingSession session(profile);
                    detail::RescueWork work;
                    auto& pass=work.result;
                    pass.tree=std::move(proposal);
                    pass.score=score;
                    const auto order=postorder(pass.tree);
                    // Outside messages on compact trees are indexed by depth.
                    // Check the actual fitted root, which may have moved.
                    std::vector<std::size_t> depth(order.size());
                    for(auto id:std::views::reverse(order)) {
                        if(const auto parent=pass.tree.nodes[id].parent)
                            depth[id]=depth[*parent]+1;
                        if(depth[id]>detail::rescue_depth_limit)
                            throw Error(ExitCode::resource,"Rescue outside workspace depth exceeded");
                    }
                    if(!optimize_impl(local,pass,share,pass.tree,pass.score,order,1))
                        pass.budget_exhausted=true;
                    work.workers=local.branch_rescore_workers_used();
                    if(profile) work.metrics=session.worker_metrics();
                    return work;
                };
                auto launch=[&](std::size_t index,unsigned lane,std::size_t share) {
                    const auto& c=ranked[rescue[index]];
                    // async copies the view before the next use of scratch.
                    return std::async(std::launch::async,refine,std::ref(*lanes[lane]),view(c),c.score,share);
                };
                auto accept=[&](std::size_t index,SearchResult& pass) {
                    const auto& c=ranked[rescue[index]];
                    if(pass.score.objective>best.score.objective+1e-8)
                        best={std::move(pass.tree),pass.score,c.action,c.eta};
                };
                return detail::ordered_rescue(result,options.max_evaluations,branches,
                                              rescue.size(),width,launch,accept);
            };
            for(auto next=parallel_rescue();next<rescue.size();++next) {
                auto& candidate=ranked[rescue[next]];++result.rescue_candidates;
                auto& refined_tree=materialize(candidate);
                const bool complete=optimize(refined_tree,candidate.score,postorder(refined_tree),1);retain(candidate);
                if(!complete) {commit();return result;}
            }
        }
        const auto accepted_before_commit=result.accepted_moves;
        commit();
        const bool parameter_plateau=free_rate_plateau&&result.accepted_moves==accepted_before_commit;
        if(parameter_plateau||!(result.score.objective>original_score+1e-8)) {
            ++result.completed_rounds;
            if(expand_on_stall&&!unrestricted_round) {
                unrestricted_round=true;
                trace("spr-broaden");
                continue;
            }
            result.stop_reason=parameter_plateau?"free-rate-small-continuous-gain":"no-improving-tested-move";
            trace("stop");
            return result;
        }
        if(!refit_after_move()) return result;
        finish_improving_round(round_start_evaluations,original_score);
    }
    result.budget_exhausted=true;result.stop_reason="max-rounds";trace("budget");return result;
}
}
