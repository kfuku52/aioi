#pragma once
#include "aioi/likelihood.hpp"
#include <limits>
#include <atomic>
#include <functional>

namespace aioi {struct SprMove;}

namespace aioi::detail {
class ZeroLengthSpr;
// Requested widths for independent unrestricted panels. The workspace
// separately bounds the number of live cut workspaces and worker threads.
constexpr bool wide_spr_panel(unsigned threads) noexcept {
    return threads==16 || threads==32 || threads==64;
}

// Indexed by the internal child and the index of its exchanged grandchild.
// Requires a fixed binary tree and a four-category reversible substitution.
std::optional<std::vector<std::array<double,2>>> nni_sequence_likelihoods(
    const Tree&,const Patterns&,const Substitution&,unsigned workers=1);

// Concurrent searches can overlap sequence workers with reconciliation workers.
// Count the threads actually scoring placements, including the main thread.
class SprScoringActivity {
public:
    // Optional coordinator callback at site-block barriers. The owner joins
    // retired reconciliation workers before returning their slots.
    std::function<unsigned()> sequence_limit;
    class Scope {
    public:
        explicit Scope(SprScoringActivity* activity) noexcept : activity_(activity) {
            if(!activity_) return;
            const auto count=activity_->active_.fetch_add(1,std::memory_order_relaxed)+1;
            auto peak=activity_->peak_.load(std::memory_order_relaxed);
            while(peak<count && !activity_->peak_.compare_exchange_weak(peak,count,std::memory_order_relaxed)) {}
        }
        ~Scope() {if(activity_) activity_->active_.fetch_sub(1,std::memory_order_relaxed);}
        Scope(const Scope&)=delete;
        Scope& operator=(const Scope&)=delete;
    private:
        SprScoringActivity* activity_;
    };
    unsigned peak() const noexcept {return peak_.load(std::memory_order_relaxed);}
private:
    std::atomic_uint active_{0},peak_{0};
};

struct SprIntervals {
    // Half-open source postorder runs. Offset counts legal moves within this panel.
    struct Range { NodeId cut; std::size_t first,last,offset; double floor; };
    struct Hit { std::size_t offset; NodeId cut,target; double score; };
    std::vector<Range> runs;
    std::vector<Hit> hits;
    std::size_t size=0,early=0,grouped=0,largest=0;
};

// Four-category reversible graft scores from a fixed binary source tree.
// Moves keep the cut stem and bisect the target edge. All three constructor
// arguments must outlive this workspace and retain their original values.
class SprSequenceLikelihood {
public:
    SprSequenceLikelihood(const Tree&,const Patterns&,const Substitution&,std::size_t radius=0,unsigned workers=1,
                          SprScoringActivity* activity=nullptr);
    ~SprSequenceLikelihood();
    static bool supports_large_local(std::size_t states) noexcept;
    unsigned workers_used() const noexcept;
    SprSequenceLikelihood(const SprSequenceLikelihood&)=delete;
    SprSequenceLikelihood& operator=(const SprSequenceLikelihood&)=delete;
    // Supply a legal move from SprCandidates on the source tree and radius.
    // Empty if the search clock expires while preparing a block of placements.
    std::optional<double> score(NodeId cut,NodeId target,
        std::size_t remaining=std::numeric_limits<std::size_t>::max());
    // Request cached outside messages for repeated sparse panels
    // during an unrestricted scan with a complete evaluation budget.
    void enable_sparse_outside();
    // Request per-pattern conditional bounds on a long, admitted LG scan.
    // Skip panel path storage when the remaining evaluation budget cannot
    // cover the neighborhood. The ordinary certificates still apply.
    void enable_lg_certificates(bool full_scan=true);
    // Independent wide LG panels with per-placement reconciliation floors.
    // Validate this generation's projections before using any target hint.
    bool enable_transfer_lg_screen();
    // Only a fixed incumbent comparison may screen joins of two zero
    // edges. Rankings, refits and replay need ordinary midpoint scores.
    bool enable_transfer_lg_screen(bool incumbent_only);
    // A long guarded DNA scan can reuse the first panel's projections.
    void enable_dna_panel_reuse();
    // Score an ordered list of legal unrestricted placements. Every site
    // and edge uses the same arithmetic as the ordinary broad scorer.
    std::optional<std::vector<double>> score_selected(std::span<const SprMove> moves);
    // Check full and half projections before enabling guarded ranked
    // panels on medium trees. An unavailable guard keeps ordinary scoring.
    bool enable_medium_screen();
    // Certify the stored source matrices and require per-cut scale and
    // fused-edge checks before any high-rate clade rejection.
    bool enable_high_rate_guard(const Tree&,const Substitution&);
    // An empty entry lost by a site-block bound or an exact conflict.
    // Set a floor of -infinity for an obligatory or exploratory placement.
    using Filtered=std::vector<std::optional<double>>;
    std::optional<Filtered> filter(std::span<const SprMove>,std::span<const double>);
    // Positive DNA, after enable_high_rate_guard. False discards the panel.
    bool filter_intervals(SprIntervals&);
    // Keep original panel indices for ranking. Both the zero-edge screen
    // and the inherited score must describe this workspace's source tree.
    // Guarded medium panels resolve only conflicts. Neutral moves retain
    // the original midpoint arithmetic for ranking.
    std::optional<Filtered> filter_zero_edges(std::span<const SprMove>,std::vector<double> floors,
                                              ZeroLengthSpr&,double inherited);
private:
    struct Impl;
    template<unsigned States> struct Workspace;
    std::unique_ptr<Impl> impl_;
};
}
