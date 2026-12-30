#pragma once
#include "aioi/search.hpp"
#include "aioi/event_decision.hpp"
namespace aioi {
struct AnalysisOptions {
    ValidationOptions input;
    std::string parameter_mode="ml",root_search="adaptive";
    std::string rate_optimizer="legacy";
    std::string traceback_mode="off";
    std::optional<std::filesystem::path> dtl_parameters,prefix;
    std::optional<std::filesystem::path> profile_timing;
    std::optional<std::filesystem::path> progress_log;
    double progress_interval=30;
    SubstitutionParameters substitution;
    SearchOptions search;
    bool force=false;
    bool sequence_seed=true;
    bool root_eta_profile=true;
    bool root_support=true;
    double x_penalty=0;
    EventDecisionOptions event_decision;
    std::string local_msc="off";
    double local_msc_mean=1;
    std::size_t local_msc_windows=16;
    std::string msc_eta="off";
    double msc_eta_strength=16;
    std::vector<std::string> arguments;
    // Appended to preserve positional initialization of the legacy fields.
    std::optional<std::size_t> memory_limit;
    bool mad_branch_brent=false;
    std::size_t loss_support_draws=256;
    std::uint32_t loss_support_seed=0;
    bool mix_loss_roots=true;
    SupportedEvents supported_events=SupportedEvents::dx;
    std::string root_evidence="auto";
    std::string terminal_nni="auto";
    unsigned root_cycles=3;
    std::string root_model="circulation";
    bool automatic_evaluations=false,automatic_rounds=false;
    std::optional<double> max_cpu_seconds;
    unsigned threads=1;
    std::optional<double> max_wall_seconds;
    bool screen_sequence_seed=false;
    bool batch_nni_positive_start_only=false;
    std::optional<std::string> initial_model,initial_model_mode;
    std::optional<std::filesystem::path> initial_model_file,write_model;
    bool fitted_positive_start=false;
    bool x_scope_profile=false;
    bool x_scope_nni=false;
    bool conversion_profile=false;
    std::optional<double> conversion_mean_length,conversion_distance;
    bool x_root_mixture=false;
    bool ancestral_conversion=false;
    bool recurrent_conversion=false;
    bool conversion_local_nni=false;
    bool conversion_refit=false;
    bool conversion_guide=false;
    bool conversion_expanded=false;
    std::string conversion_search="off";
    bool copy_background=false;
    bool beta_profile=false;
    std::optional<std::filesystem::path> x_posterior;
    std::optional<std::size_t> x_draws;
    std::optional<double> dtlx_boundary_wall_fraction;
    // Consulted only when no explicit fraction was supplied.
    bool use_default_dtlx_boundary_wall_fraction=true;
    bool gzip=false;
    bool monitor_signals=false;
};
int run_analysis(const AnalysisOptions&,bool infer);
}
