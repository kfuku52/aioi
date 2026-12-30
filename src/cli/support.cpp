#include "support_source.hpp"
#include "analysis_sampling.hpp"
#include "aioi/detail/streamed_output.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/version.hpp"
#include <algorithm>
#include <iostream>

namespace aioi::detail {
namespace {
namespace fs=std::filesystem;
constexpr std::size_t MiB=1024*1024;
}

int run_support(AnalysisOptions options,const SupportOptions& replay) try {
    std::optional<MemoryBudget> budget;
    std::size_t path_bytes=0;
    if(options.memory_limit) {
        MemoryPlan plan;
        plan.limit=*options.memory_limit;
        plan.safety=std::max(16*MiB,plan.limit/8);
        // Keep room for the 44 reserved paths plus destination, lock, staging
        // and alias checks. The publisher builds a second protected inventory.
        path_bytes=support_add(support_mul(64,path_storage(options.prefix->native())),
                               support_mul(8,path_storage(replay.run.native())));
        plan.resident=support_add(process_resident_bytes().value_or(0),path_bytes);
        budget.emplace(plan);
        try {
            budget->admit_support(plan.resident,path_bytes);
        } catch(const Error& error) {
            throw Error(error.code(),std::string(error.what())+" (output path components, observed peak "+
                        std::to_string(process_peak_bytes())+" bytes)");
        }
    }
    const OutputPrefix prefix{options.prefix->string(),options.gzip};
    std::vector<fs::path> paths{replay.run};
    const fs::path destination=prefix.data(".support.json");
    check_output_path(destination,false,paths);
    auto reserved=prefix.opposite_paths();
    reserved.emplace_back(prefix.marker());
    for(const auto* suffix:prefix.analysis_suffixes) reserved.emplace_back(prefix.data(suffix));
    for(const auto* suffix:prefix.history_suffixes) reserved.emplace_back(prefix.data(suffix));
    for(auto& path:prefix.recovery().all_paths()) reserved.push_back(std::move(path));
    for(const auto& path:reserved) if(fs::exists(fs::symlink_status(path)))
        invalid("support needs a fresh prefix: "+path.string());
    if(!fs::is_regular_file(replay.run)) invalid("Saved run must be a regular file");
    const auto saved=read_source(replay,budget);
    const auto fit=verify_fit(saved,budget,paths);
    const auto policy=replay_sampling(saved,fit,options);
    const auto& source=saved.settings;
    const auto& run=saved.record;
    const auto& args=run.at("arguments");
    const auto& state=run.at("reconciliation_state");
    const bool mad=source.search.mad_rooting;
    auto result=observable_support(fit.data.species_tree,fit.data.quality,fit.data.mapping,fit.rates,
        source.input.origin,source.input.ascertainment=="at-least-one",fit.gene,fit.eta,
        policy.draws,policy.seed,policy.mixed?&policy.weights:nullptr,mad,policy.events);
    if(policy.directional) directional_support(result,source,fit.gene,policy.weights);
    if(budget) {
        budget->check_peak();
        std::size_t bytes=support_add(4*MiB,path_bytes);
        for(const auto* key:{"reconciliation_state","arguments","inputs","model","scores","model_id"})
            bytes=support_add(bytes,json_expansion(run.at(key).dump()));
        budget->admit_support(support_baseline(*budget),bytes);
    }
    Json::Object provenance{{"saved_run_path",fs::absolute(replay.run).string()},{"saved_run_sha256",saved.digest},
        {"state_sha256",run.at("reconciliation_state_sha256")},{"software_version",run.at("software_version")},{"model_id",run.at("model_id")},
        {"status",run.at("status")},{"exit_code",double(saved.code)},{"stop_reason",run.at("search").at("stop_reason")},
        {"arguments",args},{"inputs",run.at("inputs")},{"model",run.at("model")},{"scores",run.at("scores")},
        {"fit_checksum_verified",saved.bound},{"reconciliation_state",state},
        {"root_search_mode",run.at("search").at("root_search_mode")}};
    if(saved.bound) provenance["support_fit_sha256"]=run.at("support_fit_sha256");
    Json::Object metadata{{"schema_version",std::string("0.1.0")},{"kind",std::string("support_replay")},
        {"software_name",std::string("aioi")},{"software_version",std::string(software_version)},
        {"model_id",run.at("model_id")},{"status",std::string("success")},{"exit_code",0.},
        {"refitted",false},{"searched",false},{"source",std::move(provenance)},
        {"arguments",Json::Array(options.arguments.begin(),options.arguments.end())},
        {"output_path",fs::absolute(destination).string()},
        {"root_weight_source",std::string(!policy.mixed?"fixed":policy.reuse?"saved":"recomputed")},
        {"root_evidence",policy.directional?source.root_evidence:std::string("reconciliation")},
        {"root_prior",std::string(!policy.mixed?"fixed":mad?"mad":"equal")}};
    if(budget) {
        budget->check_peak();
        metadata["memory"]=parse_json(budget->plan().json());
    }
    Json::Object reports;
    reports["observable_event_support"]=std::move(result.events);
    reports["observable_loss_support"]=std::move(result.losses);
    reports["support_sampling"]=std::move(result.sampling);
    metadata["outputs"]=std::move(reports);
    const Json record(std::move(metadata));
    auto write=[&](std::ostream& out) {write_document(out,record);out<<'\n';};
    write_streamed_output_bundle({{destination,write}},prefix.lock(),false,paths,reserved);
    write(std::cout);
    return 0;
} catch(const fs::filesystem_error& e) {
    throw Error(ExitCode::resource,e.what());
}
}
