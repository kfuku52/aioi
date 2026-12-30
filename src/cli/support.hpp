#pragma once
#include "aioi/analysis.hpp"
#include "aioi/sha256.hpp"

namespace aioi::detail {
struct SupportOptions {
    std::filesystem::path run;
    bool allow_partial=false;
};
AnalysisOptions recorded_arguments(const Json& args);
int run_support(AnalysisOptions, const SupportOptions&);

inline std::string support_evidence(const AnalysisOptions& source) {
    return source.root_evidence+"_stationary_"+source.root_model+"_midpoint_feasible_roots";
}

// Bind the ordered reconciliation state to the fitted sequence model,
// source options, evidence and outcome. Preserve the independent state
// checksum used by reconcile. These checksums detect accidental changes.
struct FitOutcome {
    double code;
    const std::string& stop;
    double evaluations,moves,updates;
    const Json& stages;
    const Json& terminal;
};

inline std::string fit_digest(const std::string& state_hash,const std::string& model_id,
    const FitOutcome& outcome,const Json& inputs,const Json& args,const Json& model,const Json& scores,
    const Json& q,const Json& sampling) {
    Sha256 digest;
    digest.update("aioi-0.1.76-fit");
    digest.update(state_hash);
    digest.update(sha256(model_id));
    digest.update(sha256(Json(Json::Array{outcome.code,outcome.stop,outcome.evaluations,
                                        outcome.moves,outcome.updates}).dump()));
    for(auto item:{&outcome.stages,&outcome.terminal,&inputs,&args,&model,&scores,&q,&sampling})
        digest.update(sha256(item->dump()));
    return digest.digest();
}

inline std::string fit_digest(const Json& run) {
    const auto& search=run.at("search");
    const auto& outputs=run.at("outputs");
    const Json empty;
    const auto& stages=run.contains("search_budget")?run.at("search_budget").at("stages"):empty;
    const auto& sampling=outputs.contains("support_sampling")?outputs.at("support_sampling"):empty;
    const FitOutcome outcome{run.at("exit_code").number(),search.at("stop_reason").string(),
        search.at("evaluations").number(),search.at("accepted_moves").number(),search.at("branch_updates").number(),
        stages,run.at("terminal_nni")};
    return fit_digest(run.at("reconciliation_state_sha256").string(),run.at("model_id").string(),outcome,
        run.at("inputs"),run.at("arguments"),run.at("model"),run.at("scores"),run.at("substitution_Q"),sampling);
}
}
