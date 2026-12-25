#pragma once
#include "aioi/input.hpp"
#include "aioi/derivation.hpp"
#include <cstdint>
#include <array>
#include <memory>
#include <span>

namespace aioi {
namespace detail {class LosslessSprScore;class DtlGraftLikelihood;class SprDtlScores;class SprDtlNeighborhood;}
namespace detail {class CladeRecBound;class RootEtaPlan;class TransferHandoff;struct RootEtaScreen;}
class CandidateTreeView;
class RootCandidates;
struct SearchModel;struct SearchOptions;struct SearchResult;
struct DtlParameters { double duplication=.1, transfer=.1, loss=.1; };
enum class RecipientAggregation {explicit_sum,positive_subtrees};
enum class ReferenceSolve {scalar,batched};
enum class OptimizedRecipients {legacy,positive_exceptions};
enum class OptimizedSolve {legacy,tree_elimination};
struct Inside {
    std::vector<double> values;
    std::vector<unsigned> counts;
    double log_scale = 0;
};
struct LinearSolverStatistics {std::size_t iterative=0,dense=0,triangular=0,max_iterations=0;double contraction_bound=1;std::size_t structured=0;};
struct ReconciliationCacheStatistics {
    std::size_t subtree_hits=0,raw_join_hits=0,joins=0,clears=0,entries=0,bytes=0;
    std::size_t topology_builds=0,topology_reuses=0,metadata_entries=0;
    std::size_t directional_hits=0,directional_stores=0,directional_evictions=0,directional_peak_bytes=0;
    std::size_t lru_evictions=0;
    std::size_t effective_entry_limit=0;
};
struct RootCacheLimits {
    std::size_t bytes=128*1024*1024,entries=8192;
};
struct InsideCacheLimits {
    std::size_t bytes=64*1024*1024,entries=4096;
};
// An execution budget for optimized inside/raw caches on this thread. Rate
// generations receive the same limit, but never share cached numeric values.
// Independent uncached/batched verifiers do not use this storage.
class InsideCacheBudget {
public:
    explicit InsideCacheBudget(InsideCacheLimits) noexcept;
    ~InsideCacheBudget();
    InsideCacheBudget(const InsideCacheBudget&)=delete;
    InsideCacheBudget& operator=(const InsideCacheBudget&)=delete;
    static InsideCacheLimits current() noexcept;
private:
    InsideCacheLimits limits_;
    InsideCacheBudget* previous_;
    static thread_local InsideCacheBudget* current_;
};
struct ReconciliationScore {
    double log_unconditional = 0;
    double log_ascertainment_correction = 0;
    double log_likelihood = 0;
    std::size_t bilinear_operations = 0;
};
struct ReconciliationGradient {
    ReconciliationScore score;
    // Derivatives in raw duplication/transfer/loss propensity and eta units.
    std::array<double,4> gradient{};
};
class ReconciliationBackend {
public:
    virtual ~ReconciliationBackend()=default;
    virtual ReconciliationScore evaluate(const Tree&,double eta=0) const=0;
    virtual ReconciliationScore evaluate(const CandidateTreeView&,double eta=0) const;
    virtual ReconciliationGradient evaluate_gradient(const Tree&,double eta=0,bool differentiate_eta=true) const;
    virtual std::unique_ptr<ReconciliationBackend> clone_parameters(DtlParameters) const=0;
    virtual double ascertainment_probability() const=0;
    virtual double extinction_residual() const {return 0;}
    virtual double finite_process_bound() const {return 0;}
    virtual LinearSolverStatistics linear_solver_statistics() const {return {};}
    virtual ReconciliationCacheStatistics cache_statistics() const {return {};}
    virtual std::size_t working_memory_bytes() const=0;
    virtual void enter_root_scan(const Tree&) const {}
    virtual void leave_root_scan() const {}
    virtual std::string numerical_diagnostics() const {return "null";}
};
class UndatedDtl : public ReconciliationBackend {
public:
    UndatedDtl(const Tree&, const QualityResult&, const std::map<std::string,std::string>&,
               DtlParameters, std::string origin="uniform", bool ascertainment=true,bool optimized=true,
               bool reuse_inside=true,RecipientAggregation reference_aggregation=RecipientAggregation::explicit_sum,
               ReferenceSolve reference_solve=ReferenceSolve::scalar,
               OptimizedRecipients optimized_recipients=OptimizedRecipients::positive_exceptions,
               OptimizedSolve optimized_solve=OptimizedSolve::tree_elimination,std::vector<double> branch_weights={});
    // Preserve the existing branch-exposure constructor.
    UndatedDtl(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,
        DtlParameters,std::string,bool,bool,bool,RecipientAggregation,ReferenceSolve,OptimizedRecipients,std::vector<double>);
    ~UndatedDtl();
    UndatedDtl(const UndatedDtl&) = delete;
    UndatedDtl& operator=(const UndatedDtl&) = delete;
    Inside leaf(const std::string&) const;
    Inside join(const Inside&, const Inside&) const;
    // Independent report-only eta-zero scores in native root order. Retain
    // per-root evaluation when directional storage exceeds the extra allowance.
    std::optional<std::vector<double>> independent_root_likelihoods(
        const RootCandidates&,std::size_t max_workspace_bytes=1024ULL*1024*1024) const;
    // Positive-eta X1 report scores with ordered dense reference terms.
    std::optional<std::vector<double>> independent_x1_root_likelihoods(
        const RootCandidates&,double eta,std::size_t max_workspace_bytes=1024ULL*1024*1024) const;
    // Fixed-rate eta-zero search scores in native root-candidate order.
    // An empty result leaves the ordinary cursor available to the search.
    std::optional<std::vector<double>> search_root_likelihoods(const RootCandidates&) const;
    std::optional<std::vector<double>> search_root_likelihoods(const RootCandidates&,unsigned workers) const;
    std::optional<std::vector<double>> search_root_likelihoods(
        const RootCandidates&,unsigned workers,std::optional<std::size_t> prefix) const;
    std::optional<std::vector<double>> search_root_likelihoods(
        const RootCandidates&,unsigned workers,std::optional<std::size_t> prefix,
        bool allow_zero_transfer) const;
    std::optional<std::vector<double>> search_root_likelihoods_windowed(const RootCandidates&,unsigned workers) const;
    // Conditional positive-eta scores in the same edge order. The search
    // cursor verifies any placement that can improve the incumbent.
    std::optional<std::vector<double>> search_positive_root_likelihoods(
        const RootCandidates&,double eta,unsigned workers,unsigned* workers_used=nullptr) const;
    // Use a private worker for one candidate shortlist. Its bounded
    // ordered-clade cache is discarded when eta changes or the worker dies.
    std::optional<std::vector<double>> candidate_root_likelihoods(
        const RootCandidates&,double eta,unsigned workers,unsigned* workers_used=nullptr);
    // Complete eta-zero tables on a private, fixed-rate shortlist worker.
    std::optional<std::vector<double>> refinement_root_likelihoods(
        const RootCandidates&,unsigned workers,unsigned* workers_used=nullptr);
    std::optional<std::vector<double>> root_eta_bound_samples(
        const RootCandidates&,double eta) const;
    bool supports_positive_nni_workers() const;
    bool supports_zero_transfer_root_workers() const;
    std::unique_ptr<UndatedDtl> positive_nni_worker() const;
    std::unique_ptr<UndatedDtl> root_eta_worker() const;
    std::unique_ptr<UndatedDtl> root_profile_worker() const;
    double log_probability(const Inside&) const;
    // Conditional X1 diagnostic. The scope is the union of mapped tips
    // below the rotating parent, invariant under either local resolution.
    ReconciliationScore evaluate_x1_scopes(const Tree&,double within,double mixed) const;
    ReconciliationScore evaluate(const Tree&, double eta=0) const override;
    ReconciliationScore evaluate(const CandidateTreeView&,double eta=0) const override;
    // A1: undated zero-transfer DL only, final fixed state, no effect on summed
    // inference. The default cell ceiling bounds diagnostic working memory.
    DlDerivation traceback_dl(const Tree&,std::size_t max_cells=8000000) const;
    // Forward derivatives of the same summed likelihood, including implicit
    // extinction/hidden-system derivatives and ascertainment. No finite differences.
    ReconciliationGradient evaluate_gradient(const Tree&,double eta=0,bool differentiate_eta=true) const override;
    const std::vector<double>& extinction() const;
    const std::vector<double>& biological_extinction() const;
    double ascertainment_probability() const override;
    double extinction_residual() const override;
    double finite_process_bound() const override;
    LinearSolverStatistics linear_solver_statistics() const override;
    ReconciliationCacheStatistics cache_statistics() const override;
    // Estimated owned working storage, excluding the shared immutable context.
    // Includes vector capacities and bounded inside-cache accounting, not RSS.
    std::size_t working_memory_bytes() const override;
    // Shares only immutable species/mapping/observation/origin configuration.
    // Rate-dependent extinction, solvers and inside caches are always rebuilt.
    std::unique_ptr<UndatedDtl> with_parameters(DtlParameters) const;
    std::unique_ptr<ReconciliationBackend> clone_parameters(DtlParameters p) const override {return with_parameters(p);}
    void enter_root_scan(const Tree& t) const override {begin_root_reuse(t);}
    void leave_root_scan() const override {end_root_reuse();}
private:
    friend class detail::LosslessSprScore;
    friend class detail::DtlGraftLikelihood;
    friend class detail::SprDtlScores;
    friend class detail::SprDtlNeighborhood;
    friend class detail::CladeRecBound;
    friend class detail::RootEtaPlan;
    friend class detail::TransferHandoff;
    friend struct detail::RootEtaScreen;
    friend class ParameterEstimator;
    friend SearchResult search_joint(Tree,SearchModel&,SearchOptions);
    bool can_screen_lossless_spr(const Tree&,double) const noexcept;
    std::vector<std::array<NodeId,3>> lossless_spr_ancestors(const Tree&) const;
    bool zero_lossless_spr(const CandidateTreeView&,double) const;
    ReconciliationScore parallel_rate_score(const Tree&,double eta,unsigned lanes) const;
    std::unique_ptr<UndatedDtl> clone_for_parallel_spr() const;
    friend class RootInsideReuse;
    void begin_root_reuse(const Tree&) const;
    void set_fixed_root_eta(double) const noexcept;
    void end_root_reuse() const;
    struct Impl;
    ReconciliationScore evaluate_legacy(const Tree&,double,std::optional<double> within={}) const;
    ReconciliationScore evaluate_optimized(const Tree&,double,const CandidateTreeView*) const;
    ReconciliationScore evaluate_batched(const Tree&,double) const;
    struct RootWindow;
    std::optional<std::vector<double>> positive_root_likelihoods(
        const RootCandidates&,double,unsigned,unsigned*,std::span<const unsigned char>) const;
    std::optional<std::vector<double>> directional_root_likelihoods(
        const RootCandidates&,std::size_t max_workspace_bytes,bool search,unsigned workers=1,double eta=0.,
        std::optional<std::size_t> prefix={},RootWindow* window=nullptr,unsigned* workers_used=nullptr,
        std::span<const unsigned char> selected={}) const;
    struct RecipientProjection {
        std::vector<double>* output;
        bool held;
    };
    enum class CopyCountStorage { dense, compact };
    Inside leaf_impl(const std::string&,CopyCountStorage) const;
    template<bool UseProjections=false>
    Inside join_impl(const Inside&,const Inside&,bool skip_recipient_means,
                     CopyCountStorage=CopyCountStorage::dense,
                     std::uint64_t left_token=0,std::uint64_t right_token=0,
                     RecipientProjection left={},RecipientProjection right={}) const;
    std::vector<Inside> join_batched(const std::vector<std::pair<const Inside*,const Inside*>>&,
                                    std::span<const std::size_t> segment_ends={}) const;
    explicit UndatedDtl(std::unique_ptr<Impl>);
    std::unique_ptr<Impl> impl_;
};
// Borrow one rate generation for a root scan. Only evaluated directions are
// stored; destruction (including an interrupted scan) releases all storage.
// No values are shared with a new parameter generation or the final verifier.
class RootInsideReuse {
public:
    RootInsideReuse(const ReconciliationBackend* model,const Tree& tree):model_(model) {if(model_) model_->enter_root_scan(tree);}
    // Opt in only when every eligible root in the scan uses this eta.
    RootInsideReuse(const ReconciliationBackend* model,const Tree& tree,double fixed_eta);
    enum class EtaProfile { inactive, active_incumbent };
    RootInsideReuse(const ReconciliationBackend* model,const Tree& tree,double fixed_eta,EtaProfile profile);
    ~RootInsideReuse() {if(model_) model_->leave_root_scan();}
    RootInsideReuse(const RootInsideReuse&)=delete;
    RootInsideReuse& operator=(const RootInsideReuse&)=delete;
private:
    const ReconciliationBackend* model_;
};
// A thread-local, model-specific search scope. Keep it outside RootInsideReuse
// so scan destruction releases values before the configured budget ends.
// It changes cache retention only, and never applies to another rate backend.
class RootCacheBudget {
public:
    RootCacheBudget(const ReconciliationBackend*,RootCacheLimits) noexcept;
    ~RootCacheBudget();
    RootCacheBudget(const RootCacheBudget&)=delete;
    RootCacheBudget& operator=(const RootCacheBudget&)=delete;
    static RootCacheLimits current_for(const UndatedDtl*) noexcept;
private:
    const UndatedDtl* model_;
    RootCacheLimits limits_;
    RootCacheBudget* previous_;
    static thread_local RootCacheBudget* current_;
};
}
