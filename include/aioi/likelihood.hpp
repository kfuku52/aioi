#pragma once
#include "aioi/input.hpp"
#include <memory>
#include <array>
#include <span>

namespace aioi {
class SequenceLikelihood;
namespace detail {
class BranchTrials;
void enable_gtr_branch_root_fold(SequenceLikelihood&) noexcept;
void enable_four_category_dtlx_model_fit(SequenceLikelihood&) noexcept;
bool compact_trial_environment() noexcept;
void set_prefit_lg_branch_profile_avx(SequenceLikelihood&, bool enabled) noexcept;
bool warm_r4_trial_environment() noexcept;
constexpr bool warm_r4_trial_shape(unsigned threads, std::size_t tips, std::size_t states, std::size_t sites) {
    return threads==8 && tips>=8192 && tips<=10'000 &&
           ((states==4 && sites>=1024 && sites<=1536) || (states==20 && sites>=512 && sites<=768));
}
// A replica shares the layout. Bound its four sets of live partials and
// scales, reserve space for thread stacks, matrices and scratch, and use at
// most half the available memory. Require 2 GiB free under the 48 GiB job
// ceiling before allocating the replica.
constexpr bool warm_r4_trial_memory(std::size_t states, std::size_t rows,
                                    std::uint64_t available, std::uint64_t resident) {
    if((states!=4 && states!=20) || !resident || resident>(46ULL<<30)) return false;
    const auto row_bytes=4*(states+1)*sizeof(double);
    return rows<=(256ULL<<20)/row_bytes && rows*row_bytes+(128ULL<<20)<=available/2;
}
}
struct SearchModel;struct SearchOptions;struct SearchResult;class CandidateTreeView;
struct SubstitutionParameters {
    std::vector<double> frequencies{.25,.25,.25,.25};
    std::vector<double> exchangeabilities{1,1,1,1,1,1}; // AC, AG, AT, CG, CT, GT
    double kappa = 2;
    double gamma_shape = 1;
    double invariant_fraction = .1;
    std::vector<double> free_rate_rates{};
    std::vector<double> free_rate_weights{};
    double omega = 1;
    std::vector<double> codon_composition{};
};
struct Substitution {
    std::size_t states = 4;
    std::vector<double> frequencies, q, rates, weights;
    std::vector<double> eigenvalues, eigenvectors;
    // Append metadata after the legacy aggregate fields to preserve positional
    // source initializers used by existing C++ callers.
    std::vector<double> empirical_exchangeabilities{}; // AA fixed table, upper triangle
    bool free_rate=false;
    std::vector<double> transition(double length) const;
};
void initialize_free_rate(const Model&, SubstitutionParameters&);
Substitution make_substitution(const Model&, Datatype, const SubstitutionParameters& = {});
struct Patterns {
    std::vector<std::string> taxa;
    std::vector<std::vector<std::uint64_t>> masks;
    std::vector<double> weights;
};
Patterns compress_patterns(const Alignment&);
// Independent, scaled native pruning used to check the CPU BEAGLE adapter.
double reference_sequence_log_likelihood(const Tree&, const Patterns&, const Substitution&);
struct EdgeLikelihood {
    Substitution substitution;
    std::vector<double> pattern_weights,coefficients,log_scales,inside,outside;
    std::vector<double> mixture_centers,category_scales;
    // Indexed by site within each cached zero-rate category. Like the mixture
    // scales, these belong to the last call to prepare_mixture().
    std::vector<std::size_t> zero_rate_slots{};
    std::vector<double> zero_rate_probabilities{};
    bool lg_branch_category_packets = false;
    void prepare_mixture();
    double evaluate(double length) const;
    std::array<double,3> derivatives(double length) const;
private:
    friend class detail::BranchTrials;
    double evaluate_impl(double,const double*) const;
    std::array<double,3> derivatives_impl(double,const double*) const;
};
class SequenceLikelihood {
    struct Impl;
public:
    // Preserve the original whole-tree BEAGLE path for existing callers.
    SequenceLikelihood(const Alignment&, Substitution, bool incremental = true);
    // Opt in when edge profiles will be reused: cached families with at least
    //1000 taxa then share native root/edge partials. Uncached checks use BEAGLE.
    SequenceLikelihood(const Alignment&, Substitution, bool incremental, bool share_root_partials);
    // Exact global pattern order and weights are retained across bounded site
    // blocks. Zero selects the current analysis policy (or the legacy path).
    SequenceLikelihood(const Alignment&, Substitution, bool incremental, bool share_root_partials,std::size_t block_patterns);
    // Optional hint for independent root scoring. A differing tree or a
    // candidate/edge request transitions to the normal owned workspace.
    SequenceLikelihood(const Alignment&, Substitution, bool incremental, bool share_root_partials,
                       std::size_t block_patterns,const Tree* fixed_root);
    // Raw worker request for the fixed GTR+R4 CLI fit.
    SequenceLikelihood(const Alignment&, Substitution, bool incremental, bool share_root_partials,
                       std::size_t block_patterns,const Tree* fixed_root,unsigned fixed_gtr_workers);
    ~SequenceLikelihood();
    SequenceLikelihood(const SequenceLikelihood&) = delete;
    SequenceLikelihood& operator=(const SequenceLikelihood&) = delete;
    double evaluate(const Tree&);
    // Producer-certified consecutive edits and same-source native SPR
    // endpoints reuse unchanged dependency rows. Expired views are rejected.
    double evaluate(const CandidateTreeView&);
    void set_substitution(Substitution);
    // Drop numeric caches and the BEAGLE instance while retaining input/model
    // metadata. A subsequent evaluation recreates its private workspace.
    void release_workspace() noexcept;
    EdgeLikelihood edge_likelihood(const Tree&,NodeId) const;
    // Overwrite an owned profile while retaining its vector capacities. The
    // original returning method still produces an independent snapshot.
    void prepare_edge_likelihood(const Tree&,NodeId,EdgeLikelihood&) const;
    // The global alignment table remains valid for the lifetime of this object,
    // including after release_workspace() or a substitution parameter update.
    const Patterns& compressed_patterns() const noexcept;
    std::size_t pattern_count() const;
    std::size_t site_block_patterns() const;
    std::string backend() const;
    void set_model_fit_workers(unsigned workers);
    unsigned model_fit_workers_used() const;
    unsigned branch_rescore_workers_used() const;
    unsigned nni_rescore_workers_used() const;
    // Permit fixed-tree pattern classes for medium-size FreeRate fits as well.
    void enable_model_fit_pattern_classes();
    bool model_fit_pattern_classes_used() const;
private:
    friend class ParameterEstimator;
    unsigned fit_worker_limit() const;
    friend void detail::enable_gtr_branch_root_fold(SequenceLikelihood&) noexcept;
    friend void detail::enable_four_category_dtlx_model_fit(SequenceLikelihood&) noexcept;
    friend void detail::set_prefit_lg_branch_profile_avx(SequenceLikelihood&, bool) noexcept;
    // Scoped to a sequence parameter fit with constant topology and lengths.
    class FixedModelFit {
    public:
        FixedModelFit(SequenceLikelihood&, const Tree&, const Model&, bool allow_category_trials, bool initial_fit);
        ~FixedModelFit();
        double evaluate(bool batched=false);
        bool begin_scalar_refinement();
        void install(Substitution);
        unsigned default_trial_width(bool initial_fit) const;
        bool can_pair_warm_trials() const;
        std::size_t trial_width(unsigned requested, bool warm_pair);
        bool evaluate_trials(std::span<Substitution>,std::span<double>);
    private:
        struct BeagleBands;
        struct PatternBand;
        struct Workspace;
        void prepare_workspace();
        bool use_parallel_serial_trials() const;
        bool use_parallel_serial_classes() const;
        bool use_parallel_compact_trials() const;
        bool use_parallel_arm_fit_trials() const;
        bool use_parallel_gtr_band_trials() const;
        bool use_independent_gradient_trials() const;
        SequenceLikelihood& owner_;
        const Tree& tree_;
        const Model& model_;
        const bool allow_category_trials_;
        bool use_classes_;
        bool defer_gtr_scaling_;
        bool beagle_matrix_fit_;
        bool four_category_dtlx_model_fit_;
        bool try_beagle_bands_ = false;
        bool try_lg_row_pad_ = true;
        std::unique_ptr<BeagleBands> beagle_bands_;
        struct TrialLanes;
        std::unique_ptr<TrialLanes> trial_lanes_;
        bool trial_lanes_refused_ = false;
        std::unique_ptr<Workspace> workspace_;
    };
    void set_substitution_impl(Substitution, bool update_backend);
    void update_site_categories(const Model&,const SubstitutionParameters&);
    bool uses_free_rate() const;
    bool pack_branch_trials() const;
    const Substitution& current_substitution() const noexcept;
    bool can_stream_cold_nni_recheck() const noexcept;
    bool can_pad_cold_lg_nni_recheck() const noexcept;
    std::optional<double> try_lg_nni_recheck(std::unique_ptr<SequenceLikelihood>&,
                                              const CandidateTreeView&) const;
    using NniRecheckBlocks=std::array<std::unique_ptr<SequenceLikelihood>,4>;
    std::unique_ptr<SequenceLikelihood> rescue_workspace(unsigned workers) const;
    std::unique_ptr<SequenceLikelihood> make_nni_recheck_full_width() const;
    std::optional<NniRecheckBlocks> make_nni_recheck_blocks() const;
    static double score_nni_recheck_blocks(NniRecheckBlocks&,const CandidateTreeView&);
    std::optional<double> try_nni_recheck_blocks(std::optional<NniRecheckBlocks>&,const CandidateTreeView&) const;
    enum class FitWork { none, matrices, sites };
    double evaluate_impl(const Tree&,const CandidateTreeView*,double* ordered_accumulator=nullptr,
                         FitWork work=FitWork::none, bool release_on_failure=true);
    explicit SequenceLikelihood(std::unique_ptr<Impl>);
    friend SearchResult search_joint(Tree,SearchModel&,SearchOptions);
    void prepare_nni_scale_order(const Tree&,const CandidateTreeView&);
    class BranchScope {
        friend class SequenceLikelihood;
        explicit BranchScope(SequenceLikelihood& owner,const Tree&);
        SequenceLikelihood& owner_;
    public:
        ~BranchScope();
        BranchScope(const BranchScope&)=delete;
        BranchScope& operator=(const BranchScope&)=delete;
    };
    BranchScope branch_scope(const Tree& tree) {return BranchScope(*this,tree);}
    void set_branch_length(Tree&,NodeId,std::optional<double>);
    std::unique_ptr<Impl> impl_;
};
std::string beagle_resources_json();
std::vector<NodeId> postorder(const Tree&);
std::string canonical_newick(const Tree&, bool lengths = true);
}
