#pragma once
#include <array>
#include <chrono>
#include <cstdint>
#include <string>

namespace aioi {
// Opt-in wall-time instrumentation. Timings never enter likelihoods, trial
// accounting, ordering, convergence or model selection. One collector per thread.
enum class TimingPhase : std::size_t {
    run,input_validation,sequence_setup,dtl_context,dtl_backend,dtl_certificate,
    extinction_observed,extinction_biological,dtl_hidden_setup,dtl_hidden_factorization,
    sequence_evaluate,edge_prepare,native_prepare,edge_outside,edge_evaluate,edge_derivatives,
    branch_optimization,dtl_parameter_fit,sequence_parameter_fit,
    reconciliation_evaluate,root_eta_profile,root_scoring,nni_generation,
    spr_generation,root_generation,search,final_verification,
    parameter_diagnostics,root_diagnostics,local_msc,output,dtl_dense_setup,dtl_inside_prepare,dtl_inside_recur,
    dtl_recipient_aggregation,dtl_linear_solve,dtl_iterative_solve,dtl_solve_residual,dtl_dense_solve,
    verification_sequence_setup,verification_reconciliation_setup,verification_scoring,
    dtl_lu_factorization,dtl_lu_pivots,dtl_lu_forward,dtl_lu_backward,dtl_lu_residual,
    reference_lu_factorization,reference_lu_pivots,reference_lu_forward,reference_lu_backward,reference_lu_residual,
    reference_recipient_explicit,reference_recipient_positive,reference_lu_batch_pack,optimized_recipient_positive,dtl_tree_factorization,dtl_tree_solve,
    mad_root_weights,mad_branch_trial,branch_newton,branch_endpoint_checks,
    branch_brent,branch_brent_endpoint,branch_coordinate_verify,mad_branch_derivatives,spr_midpoint_scoring,nni_sequence_scoring,dtl_graft_scoring,dtl_nni_scoring,
    fit_gradient,fit_line_search,fit_scalar,fit_install,fit_matrices,fit_prune,fit_ordered_sum,
    fit_band_dispatch,fit_trial_dispatch,root_profile_wait,spr_profile_wait,root_eta_bound,count
};
enum class TimingCounter : std::size_t {
    dtl_backends_completed,dtl_iterative_solves,dtl_dense_solves,dtl_triangular_solves,
    dtl_max_iterations,dtl_subtree_hits,dtl_raw_hits,dtl_joins,dtl_cache_clears,
    dtl_extinction_iterations,edge_path_hops,edge_path_pattern_categories,
    sequence_matrices,sequence_partials,native_matrices,native_partials,nni_candidates,spr_candidates,root_candidates,
    outside_messages,outside_reused,dtl_dense_systems,dtl_rate_backend_hits,dtl_rate_score_hits,dtl_rate_cache_evictions,dtl_inside_plan_builds,dtl_inside_plan_reuses,
    dtl_iterative_iterations,dtl_iterative_fallbacks,dtl_residual_rejections,dtl_recipient_calls,dtl_recipient_explicit_rows,dtl_recipient_explicit_terms,
    reference_lu_batches,reference_lu_batched_rhs,reference_lu_max_batch_width,
    dtl_directional_hits,dtl_directional_evictions,dtl_recipient_positive_calls,dtl_recipient_positive_rows,dtl_tree_solves,dtl_tree_fallbacks,dtl_tree_certificates,dtl_recipient_paired_calls,
    sequence_checked_rows,sequence_branch_rows,sequence_branch_scopes,sequence_candidate_rows,
    mad_brent_interior_trials,mad_newton_iterations,mad_newton_coordinates,dtl_graft_cuts,dtl_graft_scores,
    dtl_capped_root_scores,dtl_capped_root_directions,root_eta_bound_scores,root_eta_bound_pruned,arm_dd_attempts,arm_dd_certified,arm_transpose_checks,arm_transpose_certified,arm_recipient_pair_checks,arm_recipient_pair_certified,arm_outside_source_checks,arm_outside_source_certified,arm_shared_matrix_fits,
    arm_recipient_single_checks,arm_recipient_single_certified,dtl_lossless_spr_checks,dtl_lossless_spr_zero,spr_zero_skipped_sequence,arm_dd_nominal_residual,spr_dominated_bounds,
    spr_sister_reuses,
    spr_impossible_sequences,spr_neutral_sequences,
    spr_lg_early_targets,spr_reused_scale_blocks,spr_dtl_dot_hits,spr_dtl_source_hits,
    dtl_spr_gap_hits,spr_dtl_weighted_targets,spr_dtl_outside_rows,spr_dtl_outside_rejoins,
    spr_dtl_path_reuses,spr_x86_adjoint_checks,spr_x86_adjoint_certified,
    dtl_graft_reference_rows,dtl_graft_rejoins,dtl_graft_reused_targets,count
};
struct TimingMetric {
    std::uint64_t calls=0,inclusive_ns=0,exclusive_ns=0,max_ns=0,unwound_calls=0;
};
class TimingScope;
class TimingSession {
public:
    explicit TimingSession(bool enabled);
    ~TimingSession();
    TimingSession(const TimingSession&)=delete;
    TimingSession& operator=(const TimingSession&)=delete;
    struct WorkerMetrics {
        std::array<TimingMetric,static_cast<std::size_t>(TimingPhase::count)> phases{};
        std::array<std::uint64_t,static_cast<std::size_t>(TimingCounter::count)> counters{};
    };
    static TimingSession* current() noexcept;
    WorkerMetrics worker_metrics() const noexcept { return {phases_,counters_}; }
    void note_concurrency(unsigned workers) noexcept;
    void merge_worker(const WorkerMetrics&,unsigned concurrency) noexcept;
    std::string json() const;
    bool enabled() const {return enabled_;}
    const auto& phases() const {return phases_;}
    const auto& counters() const {return counters_;}
private:
    friend class TimingScope;
    friend void timing_count(TimingCounter,std::uint64_t) noexcept;
    friend void timing_max(TimingCounter,std::uint64_t) noexcept;
    unsigned threads_=1;
    bool enabled_;
    std::array<TimingMetric,static_cast<std::size_t>(TimingPhase::count)> phases_{};
    std::array<std::uint64_t,static_cast<std::size_t>(TimingCounter::count)> counters_{};
};
class TimingScope {
public:
    explicit TimingScope(TimingPhase) noexcept;
    ~TimingScope() {finish();}
    TimingScope(const TimingScope&)=delete;
    TimingScope& operator=(const TimingScope&)=delete;
    void finish() noexcept;
private:
    TimingSession* session_=nullptr;
    TimingScope* parent_=nullptr;
    TimingPhase phase_;
    std::chrono::steady_clock::time_point start_{};
    std::uint64_t child_ns_=0;
    int exceptions_=0;
};
void timing_count(TimingCounter,std::uint64_t amount=1) noexcept;
void timing_max(TimingCounter,std::uint64_t value) noexcept;
}
