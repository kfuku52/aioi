#pragma once
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/tree_update.hpp"
#include <functional>
#include <array>
#include <limits>
#include <set>
#include <span>
#include <unordered_map>
#include <unordered_set>

namespace aioi {
namespace detail { struct FreeRateLine; struct SprClade; class SprNeighborhoodStream; }
class LocalMscGuide;
struct JointScore {
    double sequence=0,reconciliation=0,ascertainment_correction=0,objective=0;
    double parameter_prior=0;
    double log_mad_root_weight=0;
    void update_objective() {
        objective=sequence+reconciliation+parameter_prior+log_mad_root_weight;
    }
};
struct SearchOptions {
    std::size_t max_evaluations=10000,max_rounds=10;
    bool optimize_branches=true;
    std::string topology_moves="nni",root_search="fixed";
    std::size_t spr_radius=0,candidate_refinements=8,branch_iterations=30;
    bool stream_nni=true,stream_spr=true;
    RootCacheLimits root_cache;
    InsideCacheLimits inside_cache;
    bool mad_rooting=false;
    bool mad_branch_newton=false;
    // Zero keeps the caller's fixed evaluation limit for every round.
    std::size_t automatic_round_allowance=0;
    bool nni_batching=true;
    bool spr_staging=false;
    bool nni_prefit=false;
    bool spr_batching=false;
    bool spr_expand_on_stall=false;
    bool spr_adaptive_fitting=false;
    unsigned spr_scoring_workers=1;
    double spr_stop_gain=0.;
    bool batch_capped_dtl_root_prefix=false;
    bool stream_cold_nni_rechecks=false;
    bool prefer_full_dtlx_root_cache=false;
    bool parallel_root_profiles=false;
    bool pad_cold_lg_nni_rechecks=false;
    bool batch_fixed_positive_roots=false;
    // Only the optional, losing restart can release its remaining budget.
    std::optional<double> restart_incumbent;
    // Retain single-move searches for callers that never requested
    // batches with both model and branches fixed.
    bool allow_fixed_nni_batching=false;
    bool freerate_scale_step=false;
};
struct SearchResult {
    Tree tree;JointScore score;std::size_t evaluations=0,accepted_moves=0,branch_updates=0,rounds=0;
    bool budget_exhausted=false;std::string stop_reason;
    std::size_t rescue_candidates=0;
    std::size_t root_moves=0,spr_moves=0,root_candidates=0,topology_candidates=0;
    std::size_t root_eta_evaluations=0;
    std::size_t local_msc_selected=0,local_msc_selection_rounds=0;
    std::vector<std::string> trace;
    std::size_t completed_neighborhoods=0,completed_rounds=0,evaluation_allowance=0;
    double starting_objective=-std::numeric_limits<double>::infinity();
    unsigned spr_scoring_workers_used=1,root_eta_workers_used=1;
};
struct SearchModel {
    SequenceLikelihood& sequence;
    const ReconciliationBackend* reconciliation=nullptr;
    double eta=0;
    std::function<bool(const Tree&,JointScore&,std::size_t&,std::size_t)> fit_parameters;
    std::function<bool(const Tree&,JointScore&,std::size_t&,std::size_t)> fit_sequence_parameters={};
    double eta_penalty=0;
    bool profile_root_eta=false;
    const LocalMscGuide* local_msc=nullptr;
    std::optional<double> eta_hint;
    double eta_precision=0,eta_center=0;
    bool probe_distant_tips=false;
    std::function<bool(const Tree&,JointScore&,std::size_t&,std::size_t)> fit_initial_substitution={};
    bool batch_inactive_root_eta=false;
    bool compare_model_starts=false;
    const detail::FreeRateLine* free_rate_line=nullptr;
};
double eta_regularization(double eta,double linear,double precision=0,double center=0);
JointScore score_tree(const Tree&,SequenceLikelihood&,const ReconciliationBackend*,double eta,double eta_penalty=0,double precision=0,double center=0);
struct RootEtaProfile {JointScore score;double eta=0;bool complete=true;std::size_t evaluations=0;};
// Fixed D/T/L and sequence term; endpoint/grid/Brent trials use the true X1
// likelihood. Partial profiles preserve the best evaluated eta within the cap.
RootEtaProfile profile_root_eta(const Tree&,const ReconciliationBackend&,const JointScore&,
    double eta,double penalty,std::size_t& evaluations,std::size_t budget,
    double precision=0,double center=0,std::optional<double> hint={});
RootEtaProfile profile_root_eta(const CandidateTreeView&,const ReconciliationBackend&,const JointScore&,
    double eta,double penalty,std::size_t& evaluations,std::size_t budget,
    double precision=0,double center=0,std::optional<double> hint={});
std::vector<Tree> nni_neighbors(const Tree&);
std::vector<Tree> spr_neighbors(const Tree&,std::size_t radius=0);
std::vector<Tree> root_candidates(const Tree&);
struct NniMove {NodeId child=0;unsigned which=0;};
void apply_nni(Tree&,NniMove);
// One owned snapshot, edited and restored in place; exact legacy order/layout.
// Unique gene labels imply distinct rooted NNI proposals; duplicate labels
// retain legacy canonical deduplication. A move can be materialized later.
class NniCandidates {
public:
    explicit NniCandidates(const Tree&);
    bool next();
    std::optional<std::size_t> size() const;
    const Tree& tree() const {return candidate_;}
    NniMove move() const {return move_;}
    CandidateTreeView view() const {return traversal_.view(candidate_);}
private:
    detail::CandidateTraversal traversal_;
    Tree candidate_;
    std::vector<NodeId> order_;
    std::set<std::string> keys_;
    std::size_t index_=0;
    unsigned which_=0;
    bool deduplicate_=false,active_=false;
    NniMove move_;
};
struct SprMove {NodeId pruned=0,target=0;};
void apply_spr(Tree&,SprMove);
// One candidate with bounded rollback. Binary trees with unique tip labels
// deduplicate NNI-equivalent regrafts by their exact added clade. Other
// inputs use canonical subtree interning.
class SprCandidates {
public:
    explicit SprCandidates(const Tree&,std::size_t radius=0,std::uint64_t fingerprint_mask=~std::uint64_t{0});
    ~SprCandidates();
    SprCandidates(const SprCandidates&);
    SprCandidates& operator=(const SprCandidates&);
    SprCandidates(SprCandidates&&) noexcept;
    SprCandidates& operator=(SprCandidates&&) noexcept;
    bool next();
    // Advance in the same order as next(), invalidating prior views.
    // A binary move may be scored by its endpoints alone. If requested,
    // tree() or view() constructs the candidate before returning it.
    bool next_deferred();
    // Advance over at most count unrestricted binary moves. With a
    // per-node support table, stop before any overlap. May advance
    // fewer moves, including zero, without exhausting the cursor.
    std::size_t skip_deferred(std::size_t count,std::span<const std::array<NodeId,3>> support={});
    // Append the endpoints of the same run that skip_deferred would skip.
    std::size_t append_deferred(std::size_t count,std::span<const std::array<NodeId,3>> support,
                                std::vector<SprMove>& moves);
    // Exact move count on an unrestricted, uniquely labelled binary source tree.
    // The count is independent of the cursor. Other layouts return no estimate.
    std::optional<std::size_t> unrestricted_size() const;
    // Check a bounded prefix without advancing this cursor.
    bool has_remaining(std::size_t minimum) const;
    // Traversal progress when the number of distinct proposals is unknown.
    std::size_t prune_scan_size() const;
    std::size_t completed_prune_entries() const;
    const Tree& tree() const;
    SprMove move() const;
    CandidateTreeView view() const;
private:
    struct Impl;
    friend struct detail::SprClade;
    friend class detail::SprNeighborhoodStream;
    // Only for an unrestricted private cursor advanced exclusively by
    // append_deferred into one pre-reserved, initially empty block.
    class DeferredRollback {
    public:
        DeferredRollback(SprCandidates&,const std::vector<SprMove>&) noexcept;
        DeferredRollback(const DeferredRollback&)=delete;
        DeferredRollback& operator=(const DeferredRollback&)=delete;
        ~DeferredRollback();
        void commit() noexcept {cursor_=nullptr;}
    private:
        Impl* cursor_;
        const std::vector<SprMove>& moves_;
        std::size_t cut_,target_;
        SprMove move_;
        bool ready_,deferred_,view_ready_;
    };
    bool unrestricted_binary() const noexcept;
    std::size_t take_deferred(std::size_t,std::span<const std::array<NodeId,3>>,std::vector<SprMove>*,
                              bool count_candidates=true);
    std::unique_ptr<Impl> impl_;
};
// One reusable candidate and an immutable undirected edge layout. next() keeps
// the legacy edge/child order, branch arithmetic and NodeIds. tree() is borrowed
// until the next call; callers copy only an incumbent they need to retain.
class RootCandidates {
public:
    explicit RootCandidates(const Tree&);
    // A canonical string for unrooted topology equality, independent of lengths.
    static std::string topology_key(const Tree&);
    bool next();
    std::optional<std::size_t> size() const;
    const auto& adjacency() const {return adjacent_;}
    const Tree& tree() const {return candidate_;}
    CandidateTreeView view() const {return traversal_.view(candidate_);}
private:
    detail::CandidateTraversal traversal_{true};
    using Edge=std::pair<NodeId,double>;
    Tree candidate_;
    std::vector<std::vector<Edge>> adjacent_;
    struct Pending {NodeId id,previous,parent;double length;};
    std::vector<Pending> pending_;
    std::set<std::string> keys_;
    NodeId root_=0,a_=0;
    std::size_t edge_=0;
    bool singleton_=false,deduplicate_=false,initialized_=false;
};
SearchResult search_nni(Tree,SequenceLikelihood&,const ReconciliationBackend*,double eta,SearchOptions={});
SearchResult search_joint(Tree,SearchModel&,SearchOptions={});
}
