#include "aioi/timing.hpp"
#include <algorithm>
#include <cassert>
#include <exception>
#include <iomanip>
#include <sstream>
#include <stdexcept>

namespace aioi {
namespace {
thread_local TimingSession* active_session=nullptr;
thread_local TimingScope* active_scope=nullptr;
constexpr std::array phase_names{
    "run","input_validation","sequence_setup","dtl_context","dtl_backend","dtl_certificate",
    "extinction_observed","extinction_biological","dtl_hidden_setup","dtl_hidden_factorization",
    "sequence_evaluate","edge_prepare","native_prepare","edge_outside","edge_evaluate","edge_derivatives",
    "branch_optimization","dtl_parameter_fit","sequence_parameter_fit",
    "reconciliation_evaluate","root_eta_profile","root_scoring","nni_generation",
    "spr_generation","root_generation","search","final_verification",
    "parameter_diagnostics","root_diagnostics","local_msc","output","dtl_dense_setup","dtl_inside_prepare","dtl_inside_recur",
    "dtl_recipient_aggregation","dtl_linear_solve","dtl_iterative_solve","dtl_solve_residual","dtl_dense_solve",
    "verification_sequence_setup","verification_reconciliation_setup","verification_scoring",
    "dtl_lu_factorization","dtl_lu_pivots","dtl_lu_forward","dtl_lu_backward","dtl_lu_residual",
    "reference_lu_factorization","reference_lu_pivots","reference_lu_forward","reference_lu_backward","reference_lu_residual",
    "reference_recipient_explicit","reference_recipient_positive","reference_lu_batch_pack","optimized_recipient_positive","dtl_tree_factorization","dtl_tree_solve",
    "mad_root_weights","mad_branch_trial","branch_newton","branch_endpoint_checks",
    "branch_brent","branch_brent_endpoint","branch_coordinate_verify","mad_branch_derivatives","spr_midpoint_scoring","nni_sequence_scoring","dtl_graft_scoring","dtl_nni_scoring",
    "fit_gradient","fit_line_search","fit_scalar","fit_install","fit_matrices","fit_prune","fit_ordered_sum",
    "fit_band_dispatch","fit_trial_dispatch","root_profile_wait","spr_profile_wait","root_eta_bound"};
constexpr std::array counter_names{
    "dtl_backends_completed","dtl_iterative_solves","dtl_dense_solves","dtl_triangular_solves",
    "dtl_max_iterations","dtl_subtree_hits","dtl_raw_hits","dtl_joins","dtl_cache_clears",
    "dtl_extinction_iterations","edge_path_hops","edge_path_pattern_categories",
    "beagle_matrices","beagle_partials","native_matrices","native_partials","nni_candidates","spr_candidates","root_candidates",
    "outside_messages","outside_reused","dtl_dense_systems","dtl_rate_backend_hits","dtl_rate_score_hits","dtl_rate_cache_evictions","dtl_inside_plan_builds","dtl_inside_plan_reuses",
    "dtl_iterative_iterations","dtl_iterative_fallbacks","dtl_residual_rejections","dtl_recipient_calls","dtl_recipient_explicit_rows","dtl_recipient_explicit_terms",
    "reference_lu_batches","reference_lu_batched_rhs","reference_lu_max_batch_width",
    "dtl_directional_hits","dtl_directional_evictions","dtl_recipient_positive_calls","dtl_recipient_positive_rows","dtl_tree_solves","dtl_tree_fallbacks","dtl_tree_certificates","dtl_recipient_paired_calls",
    "sequence_checked_rows","sequence_branch_rows","sequence_branch_scopes","sequence_candidate_rows",
    "mad_brent_interior_trials","mad_newton_iterations","mad_newton_coordinates","dtl_graft_cuts","dtl_graft_scores",
    "dtl_capped_root_scores","dtl_capped_root_directions","root_eta_bound_scores","root_eta_bound_pruned","arm_dd_attempts","arm_dd_certified","arm_transpose_checks","arm_transpose_certified","arm_recipient_pair_checks","arm_recipient_pair_certified","arm_outside_source_checks","arm_outside_source_certified","arm_shared_matrix_fits",
    "arm_recipient_single_checks","arm_recipient_single_certified","dtl_lossless_spr_checks","dtl_lossless_spr_zero","spr_zero_skipped_sequence","arm_dd_nominal_residual","spr_dominated_bounds",
    "spr_sister_reuses",
    "spr_impossible_sequences","spr_neutral_sequences",
    "spr_lg_early_targets","spr_reused_scale_blocks","spr_dtl_dot_hits","spr_dtl_source_hits",
    "dtl_spr_gap_hits","spr_dtl_weighted_targets","spr_dtl_outside_rows","spr_dtl_outside_rejoins",
    "spr_dtl_path_reuses","spr_x86_adjoint_checks","spr_x86_adjoint_certified",
    "dtl_graft_reference_rows","dtl_graft_rejoins","dtl_graft_reused_targets"};
static_assert(phase_names.size()==static_cast<std::size_t>(TimingPhase::count));
static_assert(counter_names.size()==static_cast<std::size_t>(TimingCounter::count));
}
TimingSession::TimingSession(bool enabled):enabled_(enabled) {
    if(enabled_) {
        if(active_session) throw std::logic_error("Nested timing sessions are not supported");
        active_session=this;
    }
}
TimingSession::~TimingSession() {
    if(enabled_) {assert(!active_scope);assert(active_session==this);active_session=nullptr;}
}
TimingSession* TimingSession::current() noexcept { return active_session; }
void TimingSession::note_concurrency(unsigned workers) noexcept {
    threads_=std::max(threads_,workers);
}
void TimingSession::merge_worker(const WorkerMetrics& worker,unsigned concurrency) noexcept {
    note_concurrency(concurrency);
    for(std::size_t i=0;i<phases_.size();++i) {
        const auto& source=worker.phases[i];auto& dest=phases_[i];
        dest.calls+=source.calls;dest.inclusive_ns+=source.inclusive_ns;dest.exclusive_ns+=source.exclusive_ns;
        dest.max_ns=std::max(dest.max_ns,source.max_ns);dest.unwound_calls+=source.unwound_calls;
    }
    for(std::size_t i=0;i<counters_.size();++i) {
        if(i==static_cast<std::size_t>(TimingCounter::dtl_max_iterations) ||
           i==static_cast<std::size_t>(TimingCounter::reference_lu_max_batch_width)) counters_[i]=std::max(counters_[i],worker.counters[i]);
        else counters_[i]+=worker.counters[i];
    }
}
TimingScope::TimingScope(TimingPhase phase) noexcept:session_(active_session),phase_(phase) {
    if(session_) {parent_=active_scope;exceptions_=std::uncaught_exceptions();start_=std::chrono::steady_clock::now();active_scope=this;}
}
void TimingScope::finish() noexcept {
    if(!session_) return;
    const auto elapsed=static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start_).count());
    assert(active_scope==this);assert(child_ns_<=elapsed);
    auto& metric=session_->phases_[static_cast<std::size_t>(phase_)];
    ++metric.calls;metric.inclusive_ns+=elapsed;metric.exclusive_ns+=elapsed-child_ns_;
    metric.max_ns=std::max(metric.max_ns,elapsed);
    metric.unwound_calls+=static_cast<std::uint64_t>(std::uncaught_exceptions()>exceptions_);
    if(parent_) parent_->child_ns_+=elapsed;
    active_scope=parent_;session_=nullptr;
}
void timing_count(TimingCounter counter,std::uint64_t amount) noexcept {
    if(active_session) active_session->counters_[static_cast<std::size_t>(counter)]+=amount;
}
void timing_max(TimingCounter counter,std::uint64_t value) noexcept {
    if(active_session) {auto& target=active_session->counters_[static_cast<std::size_t>(counter)];target=std::max(target,value);}
}
std::string TimingSession::json() const {
    if(active_scope&&active_session==this) throw std::logic_error("Close timing scopes before serializing");
    std::ostringstream out;out<<std::setprecision(17);
    std::uint64_t exclusive=0;for(const auto& metric:phases_) exclusive+=metric.exclusive_ns;
    out<<"{\"schema_version\":\"0.1.0\",\"kind\":\"opt_in_process_wall_profile\",\"enabled\":"<<(enabled_?"true":"false")
       <<",\"clock\":\"steady_clock\",\"threads\":"<<threads_<<",\"scope\":\"all_generations_in_this_session\",\"units\":\"seconds\","
       <<(threads_>1?"\"exclusive_sum_includes_overlapping_workers\":true,":"")<<"\"inclusive_times_overlap\":true,\"exclusive_sum_seconds\":"<<static_cast<double>(exclusive)*1e-9
       <<",\"phases\":{";
    for(std::size_t i=0;i<phase_names.size();++i) {
        if(i) out<<',';const auto& m=phases_[i];
        out<<'"'<<phase_names[i]<<"\":{\"calls\":"<<m.calls<<",\"inclusive_seconds\":"<<static_cast<double>(m.inclusive_ns)*1e-9
           <<",\"exclusive_seconds\":"<<static_cast<double>(m.exclusive_ns)*1e-9<<",\"max_seconds\":"<<static_cast<double>(m.max_ns)*1e-9<<",\"unwound_calls\":"<<m.unwound_calls<<'}';
    }
    out<<"},\"counters\":{";for(std::size_t i=0;i<counter_names.size();++i) {if(i) out<<',';out<<'"'<<counter_names[i]<<"\":"<<counters_[i];}
    out<<"},\"window\":\"explicit run scope; CLI entry through normal output includes input, initialization, search, verification and diagnostics; excludes process startup/exit, final object teardown and timing sidecar serialization/write; benchmark scopes are documented separately\"}\n";
    return out.str();
}
}
