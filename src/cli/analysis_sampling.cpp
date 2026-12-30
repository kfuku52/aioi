#include "analysis_sampling.hpp"
#include "support.hpp"
#include "aioi/detail/event_expression_limit.hpp"
#include "aioi/error.hpp"
#include "aioi/progress.hpp"
#include <algorithm>
#include <cmath>

namespace aioi::detail {
namespace {
bool supplied(const AnalysisOptions& options,std::string_view key) {
    return std::find(options.arguments.begin(),options.arguments.end(),key)!=options.arguments.end();
}
}

AnalysisSampling::AnalysisSampling(const AnalysisOptions& settings,bool constant_dtlx,bool legacy)
    :options(settings),loss_model(constant_dtlx) {
    // Explicit default-valued CLI controls count. Native callers also
    // express intent by changing a field without constructing an argv.
    const bool events=supplied(options,"--event-support") || options.supported_events!=SupportedEvents::dx;
    const bool roots=supplied(options,"--support-roots") || supplied(options,"--loss-support-roots") ||
        !options.mix_loss_roots;
    const bool draws=supplied(options,"--support-draws") || supplied(options,"--loss-support-draws") ||
        options.loss_support_draws!=256;
    const bool seed=supplied(options,"--support-seed") || supplied(options,"--loss-support-seed") ||
        options.loss_support_seed!=0;
    const bool posterior_seed=options.x_posterior && options.x_draws.value_or(256)>0;
    // "off" alone is a valid disablement on other models. On DTLX it
    // requests loss-only sampling when a memory plan would omit it.
    const bool requested=roots || (seed && !posterior_seed) || (draws && options.loss_support_draws) ||
                         (events && options.supported_events!=SupportedEvents::off);
    // Through 0.1.75, explicit requests were also best effort. A resource
    // error left the verified fit available, and a memory limit always
    // omitted sampling. Still validate the original controls below.
    explicit_sampling=!legacy && (requested || (events && loss_model && options.loss_support_draws && options.memory_limit) ||
        (!options.root_support && (options.root_evidence=="joint" || options.root_evidence=="sequence")));
    sampling_enabled=!options.memory_limit || explicit_sampling;
    if(legacy && options.memory_limit && requested)
        invalid("Positive sampling controls on a prior budgeted source");
    if(requested && (!loss_model || !options.loss_support_draws))
        unsupported("Event and loss sampling controls require constant undated DTLX with positive draws");
}

bool AnalysisSampling::prepare_roots(const ValidationReport& report,const SearchResult& result,
                                     DtlParameters parameters,double eta,bool circulation,bool interrupted) {
    const bool feasible=std::isfinite(result.score.objective);
    mix_losses = loss_model && options.mix_loss_roots && options.loss_support_draws &&
        sampling_enabled && feasible && !interrupted;
    event_possible=options.supported_events!=SupportedEvents::off &&
        (parameters.duplication>0 || eta>0 || (options.supported_events==SupportedEvents::dtx && parameters.transfer>0));
    const bool sample_mixed_support = mix_losses && report.species_tree.nodes.size()<=2048 && (event_possible || parameters.loss>0 ||
        std::any_of(report.quality.species.begin(),report.quality.species.end(),
            [](const auto& entry){return entry.second.detection!=1;}));
    skip_mixed_weights = sample_mixed_support && !options.root_support && !circulation &&
        !supplied(options,"--root-evidence") && detail::event_expression_limit_unavoidable(
            report.species_tree.nodes.size(),result.tree.nodes.size());
    // Preserve requested directional evidence even if both projections
    // are analytically empty and no diagnostic rows were requested.
    return (sample_mixed_support && !skip_mixed_weights) ||
        (mix_losses && (options.root_evidence=="sequence" || options.root_evidence=="joint"));
}

SupportedCalls AnalysisSampling::report_calls(const ValidationReport& report,const SearchResult& result,
                    DtlParameters parameters,double eta,const LossRootWeights& loss_weights,
                    bool explicit_circulation,bool interrupted,ProgressSession* progress) const {
    const bool feasible=std::isfinite(result.score.objective);
    Json loss_support,event_support,sampling;
    if (report.reconciliation=="DTLX") {
        const Json disabled=Json::Object{{"status",std::string("disabled")}};
        event_support=disabled;
        if (!options.loss_support_draws) loss_support=disabled;
        else if (interrupted || !loss_model || !sampling_enabled || !feasible) {
            const std::string reason = interrupted ? "interrupted" : !loss_model ? "requires_constant_undated_DTLX" :
                !sampling_enabled ? "sampling_workspace_outside_memory_plan" : "infeasible_fitted_state";
            loss_support=Json::Object{{"status",std::string("unavailable")},{"reason",reason}};
            if (options.supported_events!=SupportedEvents::off) event_support=loss_support;
        } else {
            if(progress) progress->analysis_state("observable_loss_support",result);
            try {
                if(skip_mixed_weights)
                    throw Error(ExitCode::resource,"Event decision expression ceiling exceeded");
                const auto& mapping=report.mapping;
                const bool conditioned=options.input.ascertainment=="at-least-one";
                auto reports=observable_support(report.species_tree,report.quality,mapping,
                    parameters,options.input.origin,conditioned,result.tree,eta,options.loss_support_draws,
                    options.loss_support_seed,mix_losses ? &loss_weights : nullptr,
                    options.search.mad_rooting,options.supported_events);
                loss_support=std::move(reports.losses);
                event_support=std::move(reports.events);
                sampling=std::move(reports.sampling);
            } catch (const Error& e) {
                if (e.code()!=ExitCode::resource || explicit_sampling) throw;
                loss_support=Json::Object{{"status",std::string("unavailable")},{"reason",std::string(e.what())}};
                if (options.supported_events!=SupportedEvents::off) event_support=loss_support;
                // An analytically empty loss report remains valid even when event sampling hit a limit.
                if (event_possible && parameters.loss==0 && std::all_of(report.quality.species.begin(),
                    report.quality.species.end(),[](const auto& entry){return entry.second.detection==1;}))
                    loss_support=observable_support(report.species_tree,report.quality,{},parameters,options.input.origin,
                        options.input.ascertainment=="at-least-one",result.tree,eta,options.loss_support_draws,
                        options.loss_support_seed,mix_losses ? &loss_weights : nullptr,options.search.mad_rooting,
                        SupportedEvents::off).losses;
            }
        }
    }
    SupportedCalls reports{std::move(loss_support),std::move(event_support),std::move(sampling)};
    if(explicit_circulation && loss_model) directional_support(reports,options,result.tree,loss_weights);
    return reports;
}

void directional_support(SupportedCalls& reports,const AnalysisOptions& options,const Tree& tree,
                         const LossRootWeights& loss_weights) {
    auto& [loss_support,event_support,sampling]=reports;
    // An explicit directional profile may have been computed solely for
    // diagnostics. Retain its feasible-root sampling probabilities even
    // with zero draws, so a later support pass never re-fits the profile.
    if(!loss_weights.empty() && (sampling.null() ||
       sampling.at("root_allocations").array().empty())) {
        if(sampling.null()) sampling=Json::Object{{"roots",std::string("mixed")},
            {"seed",double(options.loss_support_seed)},{"draws_requested",double(options.loss_support_draws)},
            {"histories_drawn",0.},{"loss_denominator",0.},{"event_denominator",0.},
            {"event_method",event_support.at("status")},
            {"loss_method",loss_support.at("status").string()=="ok" ?
                Json(std::string("analytical_empty")) : loss_support.at("status")}};
        auto& fields=std::get<Json::Object>(sampling.value);
        fields["allocation"]=std::string("weights_only_preorder_v1");
        fields["root_allocations"]=detail::root_weight_rows(tree,loss_weights);
    }
    for(auto* support:{&loss_support,&event_support}) {
        if(!support->null() && support->contains("conditioning"))
            std::get<Json::Object>(support->value)["root_evidence"]=detail::support_evidence(options);
    }
}
}
