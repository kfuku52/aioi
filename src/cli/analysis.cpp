#include "aioi/version.hpp"
#include "aioi/detail/x1_profile.hpp"
#include "aioi/detail/x1_hierarchy.hpp"
#include "aioi/detail/conversion.hpp"
#include "aioi/detail/conversion_search.hpp"
#include "aioi/detail/model_start.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/detail/streamed_output.hpp"
#include "root_support.hpp"
#include "support.hpp"
#include "search_interrupt.hpp"
#include "aioi/output.hpp"
#include "aioi/detail/verification_workers.hpp"
#include <bit>
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/transfer_handoff.hpp"
#include "aioi/analysis.hpp"
#include "aioi/detail/codon.hpp"
#include "aioi/detail/directional.hpp"
#include "analysis_sampling.hpp"
#include "analysis_settings.hpp"
#include "aioi/detail/mad_rooting.hpp"
#include "aioi/detail/nonreversible_roots.hpp"
#include "aioi/detail/terminal_nni.hpp"
#include "aioi/dated.hpp"
#include "aioi/history.hpp"
#include "aioi/history_io.hpp"
#include "aioi/json.hpp"
#include "aioi/timing.hpp"
#include "aioi/local_msc.hpp"
#include "aioi/error.hpp"
#include "aioi/sha256.hpp"
#include "aioi/parameters.hpp"
#include "aioi/progress.hpp"
#include "aioi/memory.hpp"
#include "aioi/detail/support_memory.hpp"
#include <chrono>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <set>
#include <sstream>
#include <sys/utsname.h>

namespace aioi {
namespace {
std::string number(double x) {if(!std::isfinite(x)) return "null";std::ostringstream out;out<<std::setprecision(17)<<x;return out.str();}
std::string array(const std::vector<double>& a) {std::string out="[";for(std::size_t i=0;i<a.size();++i) {if(i) out+=",";out+=number(a[i]);}return out+"]";}

detail::FileWriter message(std::string_view text) {
    return [text](std::ostream& out){out<<text;};
}

std::size_t repair_conflicting_zero_branches(Tree& tree, const Alignment& alignment,
                                             const std::vector<NodeId>& order) {
    // A zero-length transition is the identity. At every site, all leaves in
    // a component of zero-length edges must admit at least one common state.
    using Masks = std::vector<std::uint64_t>;
    std::vector<NodeId> component(tree.nodes.size());
    std::vector<std::vector<const Masks*>> leaves(tree.nodes.size());
    for (auto it=order.rbegin(); it!=order.rend(); ++it) {
        const auto id=*it;
        const auto& node=tree.nodes[id];
        component[id]=node.parent && node.length==0.0 ? component[*node.parent] : id;
        if (node.leaf()) leaves[component[id]].push_back(&alignment.masks.at(node.label));
    }
    std::vector<bool> conflicting(tree.nodes.size());
    for (NodeId id=0; id<leaves.size(); ++id) {
        const auto& group=leaves[id];
        if (group.size()<2) continue;
        for (std::size_t site=0; site<alignment.sites; ++site) {
            auto states=(*group.front())[site];
            for (std::size_t leaf=1; leaf<group.size() && states; ++leaf)
                states&=(*group[leaf])[site];
            if (!states) {
                conflicting[id]=true;
                break;
            }
        }
    }
    constexpr double initial_positive_length=1e-5;
    std::size_t repaired=0;
    for (auto id:order) {
        auto& node=tree.nodes[id];
        if (node.parent && node.length==0.0 && conflicting[component[id]]) {
            node.length=initial_positive_length;
            ++repaired;
        }
    }
    return repaired;
}

std::size_t analysis_path_storage(const AnalysisOptions& options) {
    // Preflight holds 17 reservations, their protected copies, a lock, 23
    // recovery paths and three names per analysis member. Allow for aliases,
    // temporaries and the publisher's second inventory after preflight.
    std::size_t bytes=options.prefix?detail::support_mul(96,detail::path_storage(options.prefix->native())):0;
    const auto& input=options.input;
    auto charge=[&](const std::filesystem::path& path,std::size_t copies) {
        bytes=detail::support_add(bytes,detail::support_mul(copies,detail::path_storage(path.native())));
    };
    // Options, input provenance, protected paths and canonicalization.
    for(const auto* path:{&input.species_tree,&input.gene_tree,&input.alignment,&input.mapping})
        charge(*path,12);
    for(const auto* path:{&input.species_quality,&input.species_metadata,&options.dtl_parameters,
                         &options.initial_model_file,&options.x_posterior})
        if(*path) charge(**path,12);
    // Auxiliary outputs can also have their own lock and staging directory.
    for(const auto* path:{&options.write_model,&options.profile_timing,&options.progress_log})
        if(*path) charge(**path,24);
    return bytes;
}

MemoryPlan input_loading_plan(std::size_t limit,std::size_t path_bytes) {
    if(!limit) invalid("memory-limit must be positive");
    // Reserve the inventory before even copying AnalysisOptions. Keep the
    // reservation in the cumulative decoded allowance through the last read.
    MemoryPlan loading;
    loading.limit=limit;
    loading.resident=detail::support_add(process_resident_bytes().value_or(0),path_bytes);
    try {
        detail::input_byte_limit(limit,loading.resident);
    } catch(const Error& error) {
        throw Error(error.code(),std::string(error.what())+" (input/output path components, observed peak "+
                    std::to_string(process_peak_bytes())+" bytes)");
    }
    return loading;
}
DtlParameters read_parameters(const std::filesystem::path& path, InputFiles& files) {
    const auto data=read_text(path,"dtl_parameters",&files);
    if(const auto* budget=MemoryBudget::current())
        budget->admit_support(detail::support_baseline(*budget),detail::json_expansion(data));
    const auto rates=parse_json(data);
    if (rates.object().size()!=3 || !rates.contains("duplication") ||
        !rates.contains("transfer") || !rates.contains("loss"))
        invalid("DTL JSON requires exactly duplication, transfer, loss");
    return {rates.at("duplication").number(),rates.at("transfer").number(),rates.at("loss").number()};
}
std::string input_records_json(const InputFiles& files) {
    Json::Object inputs{{"species_quality",nullptr}};
    for(const auto& [role,file] : files)
        inputs[role]=Json::Object{{"path",file.path.string()},{"sha256",file.sha256}};
    return Json(std::move(inputs)).dump();
}
}
namespace detail {
void RootSupportReport::write(std::ostream& output) {
    output << header;
    if (rows.empty()) return;
    bool first = true;
    for (const auto& row : rows) {
        if (!first) output << ',';
        first = false;
        output << "{\"gene_tree_newick\":";
        if (topology) output << topology->render(row.edge.first, row.edge.second);
        output << row.fields;
    }
    output << "]}";
}

std::string root_report_kind(bool mad,bool sequence,const std::string& evidence,const std::string& model) {
    std::string kind=sequence && model=="unrest" ?
        "conditional_on_returned_unrooted_tree_and_edge_lengths_UNREST_profiled_per_root_" :
        "conditional_on_returned_unrooted_tree_and_fixed_fitted_parameters_";
    kind+=mad?"mad_root_weights":"equal_root_weights";
    if(sequence && evidence=="auto") kind+="_joint_stationary_"+model+"_midpoint_reconciliation_event_weights";
    else if(sequence) kind+="_"+evidence+"_stationary_"+model+"_midpoint";
    return kind;
}

RootSupportReport conditional_roots(const Tree& tree,const ReconciliationBackend& dtl,double eta,bool mad_rooting,
                              bool emit_diagnostics,LossRootWeights* loss_weights,
                              const std::string& evidence,const detail::EdgeLogLikelihoods* seq,unsigned root_cycles,
                              const std::string& root_model,const detail::DirectionalFits& fits,bool dense_constant,
                              unsigned reference_workers,RootEvidenceMap* verified) {
    TimingScope timing(TimingPhase::root_diagnostics);
    RootInsideReuse reuse(&dtl,tree);
    std::optional<detail::MadRootWeights> mad_weights;
    if(mad_rooting) mad_weights.emplace(tree);
    RootCandidates roots(tree);std::vector<double> likelihoods,weighted;
    const auto* dense=dense_constant ? dynamic_cast<const UndatedDtl*>(&dtl) : nullptr;
    const auto independent = [&]() -> std::optional<std::vector<double>> {
        if (!dense) return std::nullopt;
        const auto dense_scores=[&] {
            detail::VerificationWorkers reference_scope(reference_workers);
            if(eta==0) return dense->independent_root_likelihoods(roots);
            return dense->independent_x1_root_likelihoods(roots,eta);
        };
        // The search workspace was released and the independent sequence verifier
        // has gone out of scope before this report. Its site buffers can fund
        // directional messages while the fixed plan, caches and RSS reserve stay live.
        if (const auto* budget = MemoryBudget::current(); budget && !seq) {
            auto phase = budget->plan();
            phase.planned_peak -= phase.sequence;
            phase.sequence = 0;
            MemoryBudget report_budget(std::move(phase));
            return dense_scores();
        }
        return dense_scores();
    }();
    const bool report_only=evidence=="auto" && seq;
    std::vector<double> event_logits;
    const auto& logits=(mad_weights || seq)?weighted:likelihoods;
    auto edge_key=[](const Tree& candidate)->std::pair<NodeId,NodeId> {
        const auto& ends=candidate.nodes[candidate.root].children;
        if (ends.empty()) return {candidate.root,candidate.root};
        return std::minmax(ends[0],ends[1]);
    };
    double seq_peak=0;
    if (seq) {
        seq_peak=std::max_element(seq->begin(),seq->end(),[](const auto& a,const auto& b){return a.second<b.second;})->second;
        if (!std::isfinite(seq_peak)) throw Error(ExitCode::numerical,"No finite directional sequence likelihood");
    }
    double feasible_peak=-std::numeric_limits<double>::infinity();
    double peak=-std::numeric_limits<double>::infinity();
    const auto& chosen=tree.nodes[tree.root].children;
    std::optional<std::size_t> chosen_index;
    while(roots.next()) {
        MemoryBudget::poll();
        const auto& ends=roots.tree().nodes[roots.tree().root].children;
        if(ends==chosen || (ends.size()==2 && chosen.size()==2 && ends[0]==chosen[1] && ends[1]==chosen[0]))
            chosen_index=likelihoods.size();
        const double ll=independent ? independent->at(likelihoods.size()) : dtl.evaluate(roots.tree(),eta).log_likelihood;
        likelihoods.push_back(ll);
        const double prior=mad_weights ? mad_weights->log_weight(roots.tree()) : 0.;
        if(report_only) event_logits.push_back(ll+prior);
        if(seq || mad_weights) {
            double score=evidence=="sequence" ? 0 : ll;
            if(seq) score+=seq->at(edge_key(roots.tree()))-seq_peak;
            if(mad_weights) score+=prior;
            weighted.push_back(score);
        }
        if(std::isfinite(ll)) feasible_peak=std::max(feasible_peak,logits.back());
        peak=std::max(peak,logits.back());
    }
    if(!std::isfinite(peak))return {};
    // RootCandidates preserves the endpoints of each unrooted edge. The
    // input validator guarantees unique tip labels, so each edge is one split.
    double total=0;for(double ll:logits) total+=std::exp(ll-peak);
    double event_peak=0,event_total=0;
    if(report_only) {
        event_peak=*std::max_element(event_logits.begin(),event_logits.end());
        for(double score:event_logits) event_total+=std::exp(score-event_peak);
    }
    double feasible_total=0;
    if(evidence=="sequence") {
        if(!std::isfinite(feasible_peak)) throw Error(ExitCode::numerical,"No feasible root for event sampling");
        for(std::size_t k=0;k<logits.size();++k)
            if(std::isfinite(likelihoods[k])) feasible_total+=std::exp(logits[k]-feasible_peak);
    }
    double entropy=0,chosen_weight=0;
    if(emit_diagnostics) {
        for(std::size_t i=0;i<logits.size();++i) {
            const double weight=std::exp(logits[i]-peak)/total;
            if(weight>0)entropy-=weight*std::log(weight);
            if(chosen_index && i==*chosen_index)chosen_weight=weight;
        }
    }
    const auto kind=detail::root_report_kind(mad_rooting,seq!=nullptr,evidence,root_model);
    const std::string cycle_field=seq && root_model=="circulation" ? "\"circulation_cycles\":"+std::to_string(root_cycles)+"," : "";
    std::string fields=cycle_field;
    if(seq && root_model!="circulation") fields+="\"root_model\":"+json_string(root_model)+",";
    RootSupportReport report;
    if(emit_diagnostics) {
        report.header="{"+fields+"\"kind\":\""+kind+"\",\"parameter_uncertainty_integrated\":false,\"is_bootstrap_support\":false,\"diagnostic_evaluations\":"+std::to_string(likelihoods.size())+",\"returned_root_weight\":"+number(chosen_weight)+",\"entropy\":"+number(entropy)+",\"normalized_entropy\":"+number(likelihoods.size()>1?entropy/std::log(likelihoods.size()):0)+",\"roots\":[";
        report.rows.reserve(likelihoods.size());
    }
    RootCandidates emitted(tree);std::size_t i=0;
    while(emitted.next()) {
        const auto& candidate=emitted.tree();
        const bool returned=chosen_index && i==*chosen_index;
        const double weight=std::exp(logits[i]-peak)/total;
        const auto edge=edge_key(candidate);
        double sampling_weight=weight;
        if(report_only) sampling_weight=std::exp(event_logits[i]-event_peak)/event_total;
        else if(evidence=="sequence") sampling_weight=std::isfinite(likelihoods[i]) ?
            std::exp(logits[i]-feasible_peak)/feasible_total : 0.;
        if(loss_weights) loss_weights->emplace(edge,sampling_weight);
        if(verified) verified->emplace(edge,RootEvidence{likelihoods[i],
            mad_weights?mad_weights->log_weight(candidate):0.,weight,sampling_weight,returned});
        if(!emit_diagnostics) {++i;continue;}
        // The cursor presents a binary rooting even for unrooted inputs.
        // Copy its orientation once and retain only the endpoints for each row.
        if (i == 0 && !candidate.nodes[candidate.root].leaf()) {
            report.topology.emplace(candidate, MemoryBudget::current() ? 0 : 512);
            if (!report.topology->available()) report.topology.reset();
        }
        std::ostringstream items;
        if (!report.topology) items << json_string(canonical_newick(candidate,false));
        items<<std::setprecision(17)<<",\"log_reconciliation\":"<<number(likelihoods[i]);
        if(seq) items<<",\"log_sequence_"<<(root_model=="nq.pfam"?"nq_pfam":root_model=="synonymous-cycle"?"synonymous_cycle":root_model)<<"\":"<<number(seq->at(edge))<<",\"event_sampling_weight\":"<<number(sampling_weight);
        if(auto it=fits.find(edge);it!=fits.end()) {
            items<<",\"unrest_relative_rates\":"<<array(it->second.relative_rates)
                 <<",\"unrest_projected_gradient\":"<<number(it->second.projected_gradient)
                 <<",\"unrest_evaluations\":"<<it->second.evaluations;
        }
        if(mad_weights) items<<",\"log_mad_root_weight\":"<<number(mad_weights->log_weight(emitted.tree()));
        items<<",\"weight\":"<<number(weight)<<",\"returned_root\":"<<(returned?"true":"false")<<"}";
        report.rows.push_back({edge, std::move(items).str()});
        ++i;
    }
    return report;
}

bool has_option(const AnalysisOptions& options,std::string_view key) {
    return std::find(options.arguments.begin(),options.arguments.end(),key)!=options.arguments.end();
}

void check_search_options(const AnalysisOptions& options,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    if(options.gzip && !options.prefix) invalid("--gzip requires --prefix");
    if(options.prefix && options.prefix->empty()) invalid("--prefix requires a nonempty path");
    if(!options.threads) invalid("--threads requires a positive integer");
    if(!infer && options.threads>1) unsupported("Multiple threads are available for infer");
    if(!infer && options.max_cpu_seconds) unsupported("max-cpu-seconds is an infer option");
    if(!infer && options.max_wall_seconds) unsupported("max-wall-seconds is an infer option");
    const bool restart=supplied("--freerate-restart");
    if(restart && (options.search.freerate_scale_step || options.max_cpu_seconds || options.memory_limit))
        unsupported("--freerate-restart cannot be combined with --freerate-scale-step on, --max-cpu-seconds or --memory-limit");
    auto fraction=options.dtlx_boundary_wall_fraction;
    if(fraction) {
        if(!(*fraction>0. && *fraction<1.)) invalid("--dtlx-boundary-wall-fraction must be off or in (0,1)");
        if(!infer || !options.max_wall_seconds)
            unsupported("--dtlx-boundary-wall-fraction requires infer with --max-wall-seconds");
    }
    if(options.search.freerate_scale_step && (options.max_cpu_seconds || options.memory_limit))
        unsupported("--freerate-scale-step on cannot be combined with --max-cpu-seconds or --memory-limit");
    const bool interval_supplied=supplied("--progress-interval");
    if(!infer&&(options.progress_log||interval_supplied)) unsupported("Progress logging is an infer option");
    if(!options.progress_log&&(interval_supplied||options.progress_interval!=30)) invalid("progress-interval requires --progress-log");
    if(options.parameter_mode!="fixed"&&options.parameter_mode!="ml") unsupported("Parameter mode must be fixed or ml; MAP priors are not implemented");
    const bool ml=options.parameter_mode=="ml";
    if(options.rate_optimizer!="legacy"&&options.rate_optimizer!="analytic") unsupported("rate-optimizer must be legacy or analytic");
    if(options.rate_optimizer!="legacy"&&(!ml||!infer)) unsupported("analytic rate optimizer requires ML inference");
    if(infer&&options.root_search!="fixed"&&options.root_search!="all"&&options.root_search!="adaptive") unsupported("Root search must be fixed, all or adaptive");
    if(infer&&options.search.topology_moves!="nni"&&options.search.topology_moves!="spr") unsupported("Topology moves must be nni or spr");
}

std::size_t prepare_x_options(AnalysisOptions& options,const ValidationReport& report) {
    const bool ml=options.parameter_mode=="ml",x1=reconciliation_has_x1(report.reconciliation);
    std::set<std::string_view> species;
    if(x1) for(const auto& item:report.mapping) species.insert(item.second);
    // Keep the explicit copy-tree spelling accepted by earlier runs.
    if(options.input.x_rate=="auto-copy") {
        if(!x1 || !ml) unsupported("--x-rate auto-copy requires DLX or DTLX ML");
        options.input.x_rate="auto";
    }
    if(options.x_draws && !options.x_posterior) invalid("--x-draws requires --x-posterior");
    if(options.x_posterior && (!x1 || report.dtl_mode!="undated" ||
       report.undated_branch_model!="constant" || options.memory_limit))
        unsupported("--x-posterior requires constant undated DLX/DTLX without --memory-limit");
    if(options.x_root_mixture && (!x1 || report.dtl_mode!="undated" ||
       report.undated_branch_model!="constant" || options.memory_limit))
        unsupported("--x-root-mixture requires constant undated DLX/DTLX without --memory-limit");
    if((options.copy_background || options.beta_profile) && species.size()!=1)
        unsupported("--x-root-mixture shape or beta requires exactly one represented species");
    if(options.x_scope_profile && (!x1 || report.dtl_mode!="undated" ||
       report.undated_branch_model!="constant" || options.memory_limit))
        unsupported("--x-scope-profile on requires constant undated DLX/DTLX without --memory-limit");
    return species.size();
}

void search_limits(AnalysisOptions& options,bool infer,std::size_t tips) {
    const double leaves=static_cast<double>(tips);
    if(infer&&options.automatic_rounds)
        options.search.max_rounds=static_cast<std::size_t>(std::clamp(2*leaves,100.0,100000000.0));
    if(infer&&options.automatic_evaluations) {
        const double platform_limit=std::min(1e12,static_cast<double>(std::numeric_limits<std::size_t>::max()/4));
        const bool unrestricted=options.search.topology_moves=="spr"&&options.search.spr_radius==0;
        const double initial=std::clamp(2048*leaves+(unrestricted?4*leaves*leaves:0),10000.0,platform_limit);
        options.search.automatic_round_allowance=static_cast<std::size_t>(initial);
        options.search.max_evaluations=static_cast<std::size_t>(std::min(platform_limit,initial*std::max(32.0,2*leaves)));
    }
}

void check_event_options(const AnalysisOptions& options,const ValidationReport& report,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    if(options.traceback_mode!="off"&&options.traceback_mode!="viterbi_derivation") unsupported("traceback-mode must be off or viterbi_derivation");
    if(options.traceback_mode!="off"&&(report.dtl_mode=="dated"||report.undated_branch_model=="scaled")) unsupported("Saved-state traceback currently supports constant undated reconciliation only");
    if(options.traceback_mode!="off"&&report.reconciliation=="none") unsupported("Traceback requires an explicit undated reconciliation model");
    if(options.rate_optimizer=="analytic"&&report.reconciliation=="none") unsupported("analytic rate optimizer requires DL, DLX, DTL or DTLX");
    const bool events_enabled=options.event_decision.mode!="off";
    if(options.search.mad_rooting&&report.reconciliation=="none")
        unsupported("--mad-rooting requires DL, DLX, DTL or DTLX reconciliation");
    if(options.search.mad_rooting&&events_enabled)
        unsupported("--mad-rooting requires --event-inference off");
    const bool mad_branch_search=infer&&options.search.mad_rooting&&options.search.optimize_branches;
    const bool constant_undated=report.dtl_mode=="undated"&&report.undated_branch_model=="constant";
    if(options.search.mad_branch_newton&&options.mad_branch_brent)
        invalid("Choose only one of --mad-branch-newton and --mad-branch-brent");
    if(options.search.mad_branch_newton&&!mad_branch_search)
        unsupported("--mad-branch-newton requires infer with --mad-rooting and branch optimization on");
    if(options.mad_branch_brent&&!mad_branch_search)
        unsupported("--mad-branch-brent requires infer with --mad-rooting and branch optimization on");
    if(options.search.mad_branch_newton&&!constant_undated)
        unsupported("--mad-branch-newton requires constant undated reconciliation");
    if(events_enabled&&(report.dtl_mode!="undated"||report.undated_branch_model!="constant"||report.reconciliation=="none")) unsupported("Event inference requires constant-undated incomparable reconciliation");
    if(options.event_decision.mode=="marginal"&&!reconciliation_has_x1(report.reconciliation)) unsupported("Marginal event refit requires DLX/DTLX");
    if(events_enabled&&options.traceback_mode=="off") unsupported("Event inference requires explicit viterbi_derivation traceback");
    if(!events_enabled&&(supplied("--event-draws")||supplied("--event-refit-rounds")||supplied("--event-seed")||supplied("--event-decoder")||supplied("--event-candidates")||supplied("--event-x-beta")||supplied("--event-stability"))) unsupported("Event controls require an enabled event-inference mode");
    if(options.event_decision.decoder!="sampled"&&(supplied("--event-candidates")||supplied("--event-x-beta")||supplied("--event-stability"))) unsupported("Event candidate count and X beta require the sampled decoder");
    if(options.event_decision.mode=="conditional"&&supplied("--event-refit-rounds")) unsupported("Event refit rounds require marginal mode");
}

bool configure_conversion(AnalysisOptions& options,ValidationReport& report,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool ml=options.parameter_mode=="ml";
    const bool select_conversion=options.conversion_search!="off";
    const bool any_conversion=options.conversion_profile || options.ancestral_conversion || options.recurrent_conversion || select_conversion;
    if(!any_conversion && (options.conversion_mean_length || options.conversion_distance))
        invalid("Conversion parameters require an enabled conversion profile");
    if(any_conversion && (report.reconciliation!="DTLX" || report.dtl_mode!="undated" ||
       report.undated_branch_model!="constant" || options.memory_limit || report.alignment.datatype!=Datatype::dna))
        unsupported("--conversion-profile requires constant undated DNA DTLX without --memory-limit");
    const bool search_ancestral=options.conversion_search=="ancestral" || options.conversion_search=="both" ||
        options.conversion_search=="recurrent";
    if(options.conversion_expanded && !options.ancestral_conversion && !options.recurrent_conversion && !search_ancestral)
        unsupported("--conversion-ancestry expanded requires an ancestral or recurrent profile or search");
    if(options.conversion_expanded)
        report.warnings.emplace_back("Additional ancestral conversion pairs use one representative undated history. Coexistence times are unknown.");
    if(options.conversion_local_nni && options.conversion_search!="recurrent")
        unsupported("--conversion-local-nni on requires --conversion-search recurrent");
    if(options.conversion_guide && options.conversion_search!="recurrent")
        unsupported("--conversion-guide on requires --conversion-search recurrent");
    if(options.conversion_refit) {
        if(!select_conversion || !ml || options.input.x_rate!="auto" || options.msc_eta!="off" ||
           (options.sequence_seed && supplied("--sequence-seed")) || supplied("--positive-start-tree") ||
           (options.root_eta_profile && supplied("--root-eta-profile")) || options.initial_model_mode=="screen")
            unsupported("--conversion-refit on requires conversion search, ML and automatic eta without seed searches, model screening or MSC fitting");
        options.sequence_seed=false;
        options.root_eta_profile=false;
        report.warnings.emplace_back("Conversion ML refits D/T/L and eta only. Substitution and tract parameters are held fixed.");
    }
    if(select_conversion && (!infer || (ml&&!options.conversion_refit) || options.root_search!="fixed" || report.gene_tree.unrooted ||
       (options.search.topology_moves!="nni" && options.search.topology_moves!="spr") ||
       options.search.spr_stop_gain>0 || options.local_msc=="select" || !options.search.candidate_refinements ||
       options.search.mad_rooting || options.x_penalty!=0 || (supplied("--nni-batching") && options.search.nni_batching)))
        unsupported("Conversion selection requires infer with fixed parameters or --conversion-refit on, rooted NNI or SPR, positive candidate refinements, no batching, MSC selection, early SPR stop or penalties");
    return search_ancestral;
}

bool terminal_enabled(const AnalysisOptions& options,const ValidationReport& report,bool infer,bool loss_model) {
    const bool terminal_eligible=infer && loss_model && report.alignment.datatype==Datatype::dna &&
        report.model.asrv=="constant" && !report.model.invariant && !options.memory_limit &&
        !options.search.mad_rooting && options.root_search!="fixed";
    if(options.terminal_nni!="auto" && options.terminal_nni!="off" && options.terminal_nni!="on")
        invalid("Unsupported terminal NNI setting");
    if(!infer && has_option(options,"--terminal-nni")) unsupported("--terminal-nni is an infer option");
    if(options.terminal_nni=="on" && !terminal_eligible)
        unsupported("Terminal NNI requires free-root constant-rate DNA, constant undated DTLX, and no MAD rooting or memory limit");
    return terminal_eligible;
}

// The original datatype, memory mode and explicit controls decide whether
// the diagnostic root profile was fitted. Only explicit sequence/joint
// evidence changes the event sampling weights.
RootPolicy root_policy(const AnalysisOptions& options,const ValidationReport& report) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool constant_undated=report.dtl_mode=="undated" && report.undated_branch_model=="constant";
    const bool loss_model=constant_undated && report.reconciliation=="DTLX";
    const bool explicit_circulation=options.root_evidence=="sequence" || options.root_evidence=="joint";
    const bool alternative=options.root_model!="circulation";
    const auto required_datatype=options.root_model=="nq.pfam" ? Datatype::aa :
        options.root_model=="synonymous-cycle" ? Datatype::codon : Datatype::dna;
    const bool homogeneous=report.model.asrv=="constant" && !report.model.invariant;
    if(alternative && options.root_evidence=="auto" && !options.root_support)
        unsupported("Automatic directional root reporting requires conditional root support");
    if(alternative && options.root_evidence=="reconciliation")
        unsupported("A directional root model requires sequence or joint root evidence");
    const bool eligible=constant_undated && report.reconciliation!="none" &&
        report.alignment.datatype==required_datatype && (options.root_model!="unrest" || homogeneous) &&
        !options.memory_limit && options.mix_loss_roots;
    const bool circulation=explicit_circulation || alternative ||
        (options.root_evidence=="auto" && eligible && (homogeneous || supplied("--root-model") || supplied("--root-cycles"))
         && loss_model && options.root_support);
    if(supplied("--root-cycles") && (!circulation || alternative))
        unsupported("--root-cycles requires active circulation root evidence");
    if((supplied("--root-model") || explicit_circulation) && !eligible)
        unsupported("Sequence root evidence requires compatible datatype and site rates (UNREST requires constant rates), mixed roots, and constant undated reconciliation without --memory-limit");
    if(circulation && !options.root_support && !(loss_model && options.loss_support_draws))
        unsupported("Sequence root evidence requires root diagnostics or mixed-root support sampling");
    return {explicit_circulation,alternative,homogeneous,circulation};
}

void check_model_options(const AnalysisOptions& options,const ValidationReport& report,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool codon=report.alignment.datatype==Datatype::codon;
    if(!infer) {
        for(const std::string name:{"--max-evaluations","--max-rounds","--spr-stop-gain","--topology-moves","--spr-radius","--candidate-refinements","--sequence-seed","--root-cache-mib","--inside-cache-mib"}) if(supplied(name)) unsupported(name+" is an infer option");
        if(supplied("--root-search")&&options.root_search!="fixed") unsupported("evaluate does not implement root search");
        if(supplied("--branch-optimization")&&options.search.optimize_branches) unsupported("evaluate does not implement explicit branch optimization yet");
    }
    if(supplied("--kappa") && !codon && report.model.base!="HKY") unsupported("--kappa requires HKY or a codon model");
    if(!codon && (supplied("--omega") || supplied("--codon-frequencies"))) unsupported("Codon parameters require codon input");
    if(codon && supplied("--frequencies")) unsupported("Use --codon-frequencies for codon input");
    if(supplied("--exchangeabilities")&&report.model.base!="GTR") unsupported("--exchangeabilities applies to GTR only");
    if(supplied("--frequencies")&&report.alignment.datatype==Datatype::aa) unsupported("LG/WAG use fixed empirical state frequencies");
    if(supplied("--frequencies")&&report.model.base=="JC") unsupported("JC fixes state frequencies to one quarter");
}

// Validate explicitly requested controls before resolving automatic
// batching. Producers report the effective flags alongside the original argv.
SearchSettings configure_search(AnalysisOptions& options,const ValidationReport& report,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool ml=options.parameter_mode=="ml",restart=supplied("--freerate-restart");
    const bool select_conversion=options.conversion_search!="off";
    const bool loss_model=report.reconciliation=="DTLX" && report.dtl_mode=="undated" &&
        report.undated_branch_model=="constant";
    for(const std::string name:{"--root-cache-mib","--inside-cache-mib"})
        if(supplied(name)&&report.reconciliation=="none") unsupported(name+" requires DL, DLX, DTL or DTLX");
    detail::check_model_options(options,report,infer);
    const bool free_rate=report.model.asrv=="free-rate";
    const bool r4=free_rate && report.model.categories==4 && !report.model.invariant &&
        (report.model.base=="GTR" || report.model.base=="LG");
    const bool fit_r4_line=infer && ml && loss_model && r4;
    if((restart || options.search.freerate_scale_step) && (!fit_r4_line || !options.search.optimize_branches ||
       options.search.mad_rooting || options.local_msc=="select" || select_conversion))
        unsupported(std::string(restart?"--freerate-restart":"--freerate-scale-step on")+
                    " requires constant undated DTLX ML infer with GTR+R4 or LG+R4 and branch optimization, "
                    "without MAD rooting, local MSC selection or conversion search");
    const bool batch_eligible=infer&&ml&&!select_conversion&&free_rate&&options.search.optimize_branches&&
        options.search.topology_moves=="spr"&&options.search.stream_nni&&
        !options.search.mad_rooting&&options.local_msc!="select";
    // Grouping fixed-parameter NNIs is opt-in. The ML default and
    // the positive-start policy remain independent of this mode.
    const bool fixed_batch=supplied("--nni-batching") && options.search.nni_batching &&
        !options.batch_nni_positive_start_only && infer && options.parameter_mode=="fixed" &&
        free_rate && !options.search.optimize_branches &&
        (options.search.topology_moves=="spr" || options.search.topology_moves=="nni") &&
        options.search.stream_nni && !options.search.mad_rooting && options.local_msc!="select" &&
        !options.search.nni_prefit;
    if(supplied("--nni-batching")&&options.search.nni_batching&&!batch_eligible&&!fixed_batch)
        unsupported("--nni-batching on requires FreeRate inference with ordinary candidates and roots, plus ML SPR with branch optimization or fixed parameters and branches");
    if(options.batch_nni_positive_start_only && (!batch_eligible || !reconciliation_has_x1(report.reconciliation) ||
       options.input.x_rate!="auto" || !options.search.nni_batching))
        unsupported("--nni-batching positive-start requires eligible DLX or DTLX inference with automatic eta");
    const bool explicit_positive_tree=options.fitted_positive_start || supplied("--positive-start-tree");
    if(explicit_positive_tree && (!infer || !ml || report.reconciliation!="DTLX" || options.input.x_rate!="auto"))
        unsupported("--positive-start-tree requires DTLX ML inference with automatic eta");
    options.search.nni_batching=options.search.nni_batching&&(batch_eligible||fixed_batch);
    options.search.allow_fixed_nni_batching=fixed_batch;
    if(options.search.spr_staging&&(!batch_eligible||report.model.categories!=4||
       (options.search.spr_radius>0&&options.search.spr_radius<4)))
        unsupported("--spr-staging on requires four-category FreeRate ML SPR with branch optimization, radius 0 or at least 4, and ordinary candidate and root scoring");
    if(options.search.spr_expand_on_stall&&(!batch_eligible||report.model.categories!=4||
       options.search.spr_radius!=0||!options.search.stream_spr))
        unsupported("Radius-four staged expansion requires four-category FreeRate ML SPR with branch optimization, radius 0, and ordinary candidate and root scoring");
    if(options.search.nni_prefit&&(!options.search.nni_batching||report.model.categories!=4))
        unsupported("--nni-prefit on requires four-category FreeRate ML SPR with NNI batching enabled");
    if(supplied("--spr-stop-gain")&&!options.search.spr_adaptive_fitting)
        unsupported("--spr-stop-gain requires --spr-staging radius4-adaptive");
    if(options.search.spr_batching&&(!batch_eligible||report.model.categories!=4||
       (!options.search.spr_radius&&!options.search.spr_adaptive_fitting)))
        unsupported("--spr-batching on requires eligible four-category FreeRate SPR with a positive radius or adaptive staging");
    return {free_rate,r4,fit_r4_line,explicit_positive_tree};
}

std::string model_start(AnalysisOptions& options,const ValidationReport& report) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool imported=options.initial_model.has_value();
    const bool ml=options.parameter_mode=="ml";
    if(options.initial_model_mode && !imported) invalid("--initial-model-mode requires an initial model");
    const auto start_mode=options.initial_model_mode.value_or("direct");
    if(start_mode!="direct" && start_mode!="screen") unsupported("--initial-model-mode must be direct or screen");
    if(imported || options.write_model) {
        if(!ml) unsupported("Model transfer requires --parameter-mode ml");
        detail::check_transfer_model(report.model);
    }
    if(imported) {
        for(const auto* option:{"--frequencies","--exchangeabilities","--gamma-shape","--free-rate-rates","--free-rate-weights"})
            if(supplied(option)) invalid(std::string(option)+" conflicts with an initial model");
        options.substitution=detail::parse_model_start(*options.initial_model,report.model,report.alignment);
    }
    // Diagnose unsupported transfers and conflicting starts before checking site rates.
    const bool free_rate=report.model.asrv=="free-rate";
    const bool free_rates_supplied=supplied("--free-rate-rates"),free_weights_supplied=supplied("--free-rate-weights");
    if((free_rates_supplied||free_weights_supplied)&&!free_rate) unsupported("FreeRate parameters require +R");
    if(free_rate&&(free_rates_supplied!=free_weights_supplied||(!ml&&!free_rates_supplied)))
        invalid("Supply both --free-rate-rates and --free-rate-weights for fixed FreeRate or a custom ML start");
    if(supplied("--gamma-shape")&&report.model.asrv!="gamma") unsupported("--gamma-shape requires +G");
    if(supplied("--invariant-fraction")&&!report.model.invariant) unsupported("--invariant-fraction requires +I");
    return start_mode;
}

void check_diagnostics(const AnalysisOptions& options,const ValidationReport& report,bool infer) {
    auto supplied=[&](std::string_view key){return has_option(options,key);};
    const bool ml=options.parameter_mode=="ml";
    if(supplied("--x-rate")&&!reconciliation_has_x1(report.reconciliation)) unsupported("--x-rate requires DLX or DTLX");
    if(supplied("--x-penalty")&&!reconciliation_has_x1(report.reconciliation)) unsupported("--x-penalty requires DLX or DTLX");
    if(supplied("--root-eta-profile")&&options.root_eta_profile&&(!infer||!ml||!reconciliation_has_x1(report.reconciliation)||options.input.x_rate!="auto")) unsupported("Root eta profiling requires auto-DLX/DTLX ML inference");
    if(supplied("--root-support")&&options.root_support&&report.reconciliation=="none") unsupported("Conditional root support requires a reconciliation model");
    if(supplied("--time-unit")&&report.species_units!="time") unsupported("time-unit requires declared species time units");
    if(supplied("--dated-max-step")&&report.dtl_mode!="dated") unsupported("dated-max-step requires dated mode");
    if(report.gene_tree.unrooted&&!infer) unsupported("evaluate requires an explicitly rooted binary gene tree");
    if(report.dtl_mode=="dated"&&(options.local_msc!="off"||options.msc_eta!="off")) unsupported("Local MSC diagnostics/guidance currently support undated inference only");
    if(options.local_msc!="off"&&options.local_msc!="diagnostic"&&options.local_msc!="select") unsupported("unsupported local MSC mode");
    const bool eta_guided=options.msc_eta!="off",eta_regularized=options.msc_eta=="regularized";
    if(eta_guided&&options.msc_eta!="proposal"&&!eta_regularized) unsupported("unsupported MSC eta mode");
    if(supplied("--msc-eta-strength")&&!eta_regularized) unsupported("msc-eta-strength requires regularized MSC eta mode");
    if(eta_guided&&(!infer||!ml||report.reconciliation!="DTLX"||report.model.text!="JC"||options.input.x_rate!="auto"||options.search.max_evaluations<30)) unsupported("MSC eta guidance requires DNA JC auto-DTLX ML infer and at least 30 evaluations");
    if(eta_guided&&(options.local_msc=="select"||options.x_penalty>0)) unsupported("Initial MSC eta guidance cannot combine candidate selection or linear eta penalty");
    if(options.local_msc=="off"&&!eta_guided&&(supplied("--local-msc-mean")||supplied("--local-msc-windows"))) unsupported("local MSC controls require an enabled local-msc or msc-eta mode");
    if(options.local_msc!="off"&&(report.reconciliation!="DTLX"||report.model.text!="JC")) unsupported("initial local MSC diagnostic/selection requires DNA JC DTLX");
    if(options.local_msc=="select"&&(!infer||!options.search.optimize_branches||!options.search.candidate_refinements||options.search.max_evaluations<30)) unsupported("local MSC selection requires branch-refining inference and at least 30 evaluations");
    if(options.memory_limit) {
        if(report.dtl_mode=="dated"||options.event_decision.mode!="off"||options.traceback_mode!="off"||options.local_msc!="off"||options.msc_eta!="off")
            unsupported("memory-limit currently supports undated sequence/DL/DLX/DTL/DTLX analyses without traceback, event inference or local MSC");
        if(options.search.mad_rooting) unsupported("--memory-limit does not yet account for MAD rooting workspace");
    }
    if(supplied("--sequence-seed")&&!ml) unsupported("sequence-seed applies to ML inference only");
}

SubstitutionParameters initial_substitution(const AnalysisOptions& options,const ValidationReport& report,
                                                    bool select_conversion) {
    auto substitution_parameters=options.substitution;
    if(report.alignment.datatype==Datatype::codon && substitution_parameters.codon_composition.empty())
        substitution_parameters.codon_composition=detail::empirical_codon_composition(report.alignment,report.model);
    initialize_free_rate(report.model,substitution_parameters);
    if(report.model.asrv=="free-rate" && options.parameter_mode=="ml" && !select_conversion) {
        auto& rates=substitution_parameters.free_rate_rates;
        auto& weights=substitution_parameters.free_rate_weights;
        const auto anchor=std::max_element(rates.begin(),rates.end());
        const auto index=static_cast<std::size_t>(anchor-rates.begin());
        std::swap(*anchor,rates.back());
        std::swap(weights[index],weights.back());
    }
    return substitution_parameters;
}

Tree initial_gene_tree(const AnalysisOptions& options,const ValidationReport& report,bool infer,
                               std::size_t& initialized,std::size_t& repaired_zero_branches) {
    Tree tree=report.gene_tree;
    const auto initial_order=postorder(tree);
    bool has_zero_branch=false;
    for(auto id:initial_order) {
        if(id==tree.root) continue;
        auto& length=tree.nodes[id].length;
        if(!length) {
            if(!infer) invalid("evaluate requires explicit substitution length on every non-root gene branch");
            length=.1;++initialized;
        }
        has_zero_branch=has_zero_branch || length==0.0;
    }
    if(infer && options.search.optimize_branches && report.alignment.datatype==Datatype::dna && has_zero_branch)
        repaired_zero_branches=repair_conflicting_zero_branches(tree,report.alignment,initial_order);
    return tree;
}

void check_positive_start(const AnalysisOptions& options,std::size_t available) {
    if(available>=200) return;
    if(options.fitted_positive_start || has_option(options,"--positive-start-tree"))
        unsupported("--positive-start-tree requires at least 200 evaluations");
    if(options.batch_nni_positive_start_only)
        unsupported("--nni-batching positive-start requires at least 200 evaluations");
}
}

int run_analysis(const AnalysisOptions& requested,bool infer) try {
    detail::check_search_options(requested,infer);
    detail::CpuBudget cpu(requested.max_cpu_seconds,detail::process_cpu_seconds,requested.max_wall_seconds);
    std::optional<MemoryBudget> memory_budget;
    const auto path_bytes=requested.memory_limit?analysis_path_storage(requested):0;
    if(requested.memory_limit) memory_budget.emplace(input_loading_plan(*requested.memory_limit,path_bytes));
    auto options=requested;
    auto supplied=[&](const std::string& name) {return std::find(options.arguments.begin(),options.arguments.end(),name)!=options.arguments.end();};
    const bool restart=supplied("--freerate-restart");
    auto fraction=options.dtlx_boundary_wall_fraction;
    auto inputs=detail::validation_input_paths(options.input);
    for(const auto* p:{&options.dtl_parameters,&options.initial_model_file})
        if(*p) inputs.push_back(**p);
    if(memory_budget) detail::remaining_after_plain_inputs(
        detail::input_byte_limit(*options.memory_limit,memory_budget->plan().resident),inputs);
    if(options.x_posterior) inputs.push_back(*options.x_posterior); // Unsupported with --memory-limit.
    const detail::OutputPrefix prefix{options.prefix?options.prefix->string():"",options.gzip};
    std::vector<std::filesystem::path> reserved;
    auto protected_paths=inputs;
    if(options.prefix) {
        check_output_path(prefix.data(".run.json"),options.force,inputs);
        reserved=prefix.reserved_for_analysis();
        for(const auto& path:reserved) {
            if(std::filesystem::exists(std::filesystem::symlink_status(path))) invalid("Reserved output exists: "+path.string());
            protected_paths.push_back(path);
        }
        protected_paths.emplace_back(prefix.lock());
        for(auto& path:prefix.recovery().all_paths()) protected_paths.push_back(std::move(path));
        for(const auto* suffix:prefix.analysis_suffixes) {
            auto path=prefix.data(suffix);
            check_output_path(path,options.force,protected_paths);
            protected_paths.push_back(path);
            protected_paths.emplace_back(prefix.base+suffix+".tmp");
            protected_paths.emplace_back(prefix.base+suffix+".gz.tmp");
        }
    }
    if(options.write_model) {
        check_output_path(*options.write_model,options.force,protected_paths);
        if(options.prefix && std::filesystem::weakly_canonical(std::filesystem::absolute(*options.write_model).parent_path())!=
                             std::filesystem::weakly_canonical(std::filesystem::absolute(*options.prefix).parent_path()))
            invalid("--write-model must share the --prefix directory");
        protected_paths.push_back(*options.write_model);
        if(!options.prefix) protected_paths.emplace_back(options.write_model->string()+".writer-lock");
    }
    if(options.profile_timing) {
        check_output_path(*options.profile_timing,options.force,protected_paths);
        protected_paths.push_back(*options.profile_timing);
        protected_paths.emplace_back(options.profile_timing->string()+".tmp");
        protected_paths.emplace_back(options.profile_timing->string()+".writer-lock");
    }
    if(options.progress_log) {
        if(!std::isfinite(options.progress_interval)||options.progress_interval<.001||options.progress_interval>86400) invalid("progress-interval must be in [0.001,86400] seconds");
        check_output_path(*options.progress_log,options.force,protected_paths);
    }
    protected_paths.clear();
    TimingSession timing_session(options.profile_timing.has_value());
    TimingScope run_timing(TimingPhase::run);
    auto write_timing=[&] {
        if(options.profile_timing) {
            const auto timing=timing_session.json();
            write_output_bundle({{*options.profile_timing,timing}},options.profile_timing->string()+".writer-lock",options.force,inputs);
        }
    };
    const auto start=std::chrono::steady_clock::now();
    const bool ml=options.parameter_mode=="ml";
    auto report=[&] {TimingScope timing(TimingPhase::input_validation);return validate_inputs(options.input,true);}();
    const bool x1=reconciliation_has_x1(report.reconciliation);
    const auto represented_species=detail::prepare_x_options(options,report);
    std::vector<detail::X1Component> x_prior;
    if(options.x_posterior) {
        const auto data=parse_json(read_text(*options.x_posterior,"x_prior",&report.input_files));
        x_prior=detail::parse_x1_prior(data,represented_species);
    }
    detail::search_limits(options,infer,report.alignment.masks.size());
    detail::check_event_options(options,report,infer);
    const bool events_enabled=options.event_decision.mode!="off";
    const bool mad_branch_search=infer&&options.search.mad_rooting&&options.search.optimize_branches;
    const bool constant_undated=report.dtl_mode=="undated"&&report.undated_branch_model=="constant";
    const bool select_conversion=options.conversion_search!="off";
    const bool search_ancestral=detail::configure_conversion(options,report,infer);
    constexpr std::size_t minimum_boundary_evaluations=200;
    const bool boundary_wall_supported=ml && report.reconciliation=="DTLX" && options.input.x_rate=="auto" &&
        options.root_eta_profile && !select_conversion;
    if(fraction && !boundary_wall_supported)
        unsupported("--dtlx-boundary-wall-fraction requires automatic DTLX ML with root eta profiling and no conversion search");
    if(fraction && options.search.max_evaluations<minimum_boundary_evaluations)
        unsupported("--dtlx-boundary-wall-fraction requires at least 200 search evaluations");
    // Early global stops also report the policy. Recheck the available work
    // after any guide has charged its actual evaluations.
    if(!fraction && options.use_default_dtlx_boundary_wall_fraction && infer && options.max_wall_seconds &&
       boundary_wall_supported && options.search.max_evaluations>=minimum_boundary_evaluations)
        fraction=0.975;
    const bool loss_model = report.reconciliation=="DTLX" && constant_undated;
    const bool terminal_eligible=detail::terminal_enabled(options,report,infer,loss_model);
    const auto [explicit_circulation,alternative,homogeneous,circulation]=detail::root_policy(options,report);
    detail::AnalysisSampling sampling_plan(options,loss_model);
    const bool codon=report.alignment.datatype==Datatype::codon;
    const auto [free_rate,r4,fit_r4_line,explicit_positive_tree]=detail::configure_search(options,report,infer);
    if(options.initial_model && options.initial_model_file)
        invalid("Choose one of --initial-model and --initial-model-file");
    if(options.initial_model_file) {
        auto line=read_text(*options.initial_model_file,"initial_model",&report.input_files);
        if(line.ends_with('\n')) {
            line.pop_back();
            if(line.ends_with('\r')) line.pop_back();
        }
        options.initial_model=std::move(line);
    }
    const bool imported=options.initial_model.has_value();
    const auto start_mode=detail::model_start(options,report);
    const bool free_rates_supplied=supplied("--free-rate-rates");
    detail::check_diagnostics(options,report,infer);
    const bool eta_guided=options.msc_eta!="off",eta_regularized=options.msc_eta=="regularized";
    auto substitution_parameters=detail::initial_substitution(options,report,select_conversion);
    auto substitution=make_substitution(report.model,report.alignment.datatype,substitution_parameters);
    DtlParameters parameters{};
    if(report.reconciliation!="none" && options.dtl_parameters)
        parameters=read_parameters(*options.dtl_parameters,report.input_files);
    if(options.memory_limit) {
        MemoryRequest request;
        request.limit=*options.memory_limit;request.resident=process_resident_bytes().value_or(0);
        request.sequences=report.alignment.masks.size();request.patterns=count_sequence_patterns(report.alignment);
        request.states=substitution.states;request.categories=substitution.rates.size();
        request.species_nodes=report.reconciliation=="none"?0:report.species_tree.nodes.size();
        request.infer=infer;request.optimize_branches=options.search.optimize_branches;
        request.root_diagnostics=options.root_support||(infer&&options.root_search!="fixed");
        if(supplied("--root-cache-mib")||options.search.root_cache.bytes!=RootCacheLimits{}.bytes||options.search.root_cache.entries!=RootCacheLimits{}.entries) {
            request.root_ceiling=options.search.root_cache.bytes;request.root_entry_ceiling=options.search.root_cache.entries;
        }
        if(supplied("--inside-cache-mib")||options.search.inside_cache.bytes!=InsideCacheLimits{}.bytes||options.search.inside_cache.entries!=InsideCacheLimits{}.entries) {
            request.inside_ceiling=options.search.inside_cache.bytes;request.inside_entry_ceiling=options.search.inside_cache.entries;
        }
        auto plan=plan_memory(request);
        options.search.root_cache={plan.root_cache,plan.root_entries};
        options.search.inside_cache={plan.inside_cache,plan.inside_entries};
        std::size_t decoded=0;
        for(const auto& item:report.input_files) decoded+=item.second.decoded_bytes;
        std::cerr<<"aioi: memory plan: limit="<<plan.limit<<" bytes, decoded input="<<decoded<<" bytes, planned peak="<<plan.planned_peak
                 <<", site block="<<plan.block_patterns<<"/"<<plan.patterns
                 <<", root/inside="<<plan.root_cache<<"/"<<plan.inside_cache
                 <<" bytes; OS hard RSS enforcement is off\n";
        memory_budget.emplace(std::move(plan));
    }
    InsideCacheBudget analysis_cache(options.search.inside_cache);
    std::unique_ptr<ReconciliationBackend> dtl;double eta=0;
    if(report.reconciliation!="none") {
        if(!options.dtl_parameters&&!ml) invalid("Fixed reconciliation requires --dtl-parameters JSON_FILE");
        if(!options.dtl_parameters) {parameters={.1,reconciliation_has_transfer(report.reconciliation)?.1:0,.2};if(report.dtl_mode=="dated") {parameters.duplication/=report.time->scale;parameters.transfer/=report.time->scale;parameters.loss/=report.time->scale;}}
        if(!reconciliation_has_transfer(report.reconciliation)&&parameters.transfer!=0) invalid("DL/DLX requires transfer=0");
        if(reconciliation_has_x1(report.reconciliation)) {
            if(options.input.x_rate.starts_with("fixed:")) eta=parse_number(options.input.x_rate.substr(6),"X1 eta");
            else if(!ml) unsupported("Fixed DLX/DTLX requires --x-rate fixed:FRACTION");
            else eta=.05;
        }
    } else if(options.dtl_parameters) invalid("DTL parameters supplied with reconciliation none");
    std::size_t initialized=0,repaired_zero_branches=0;
    Tree tree=detail::initial_gene_tree(options,report,infer,initialized,repaired_zero_branches);
    const Tree initial_tree=tree;const auto initial_rates=parameters;const double initial_eta=eta;
    std::optional<detail::SearchInterrupt> interrupts;
    if(options.monitor_signals && infer && options.prefix && loss_model && !select_conversion &&
       options.msc_eta=="off" && options.local_msc=="off") {
        interrupts.emplace();
        cpu.watch(interrupts->flag());
    }
    std::unique_ptr<ProgressSession> progress;
    if(options.progress_log) {
        if(!options.progress_log->parent_path().empty()) std::filesystem::create_directories(options.progress_log->parent_path());
        progress=std::make_unique<ProgressSession>(*options.progress_log,options.progress_interval,options.search.max_evaluations,options.force);
    }
    const double boundary_deadline=fraction ? *fraction * *options.max_wall_seconds : 0.;
    Json::Object boundary_wall;
    if(fraction) boundary_wall={{"fraction",*fraction},{"deadline_seconds",boundary_deadline},
                                {"reached",false},{"main_started",false}};
    auto no_scored_state=[&] {
        if(interrupts && interrupts->status()) {
            std::cerr<<"aioi: interrupted before a scored state was available\n";
            return interrupts->status();
        }
        const double search_cpu=cpu.elapsed(),search_wall=cpu.wall_elapsed();
        std::ostringstream out;
        out<<"{\"schema_version\":\"0.1.0\",\"software_version\":" << json_string(software_version) << ",\"software_name\":\"aioi\","
              "\"status\":\"budget_exhausted\",\"exit_code\":6,\"output_contract\":\"no-scored-state\",\"model_id\":"
           <<json_string(report.model.text+":"+report.reconciliation)
           <<",\"inputs\":"<<input_records_json(report.input_files)
           <<",\"search\":{\"seed\":0,\"exhaustive\":false,\"stop_reason\":"<<json_string(detail::CpuBudget::stop_reason())
           <<",\"evaluations\":0},\"warnings\":[]";
        auto add_limit=[&](const char* field,double limit,double elapsed,double total) {
            out<<","<<json_string(field)<<":{\"limit_seconds\":"<<number(limit)<<",\"search_seconds\":"<<number(elapsed)
               <<",\"overshoot_seconds\":"<<number(std::max(0.,elapsed-limit))
               <<",\"verification_seconds\":0,\"through_report_seconds\":"<<number(total)<<"}";
        };
        if(fraction) out<<",\"dtlx_boundary_wall\":"<<Json(boundary_wall).dump();
        if(options.max_cpu_seconds) add_limit("cpu_budget",*options.max_cpu_seconds,search_cpu,cpu.elapsed());
        if(options.max_wall_seconds) add_limit("wall_budget",*options.max_wall_seconds,search_wall,cpu.wall_elapsed());
        out<<"}\n";
        if(options.prefix) {
            if(memory_budget) memory_budget->admit_support(detail::support_baseline(*memory_budget),path_bytes);
            const auto record=out.str();
            std::vector<detail::StreamedOutputFile> files{{prefix.data(".gene_tree.nwk"),std::nullopt},
                {prefix.data(".species_quality.used.tsv"),std::nullopt},{prefix.data(".search.jsonl"),std::nullopt},
                {prefix.data(".diagnostics.json"),message(record)}};
            if(options.write_model) files.push_back({*options.write_model,std::nullopt});
            files.push_back({prefix.data(".run.json"),message(record)});
            try {detail::write_streamed_output_bundle(files,prefix.lock(),options.force,inputs,reserved,nullptr,[&]{if(interrupts) interrupts->check_report();});}
            catch(const detail::ReportInterrupted&) {return interrupts->status();}
        }
        std::cout<<out.str();
        run_timing.finish();
        write_timing();
        if(progress) {SearchResult empty;empty.budget_exhausted=true;empty.stop_reason=detail::CpuBudget::stop_reason();progress->finish(empty,6);}
        return 6;
    };
    if(detail::CpuBudget::expired()) return no_scored_state();
    if(report.reconciliation!="none")
        dtl=make_reconciliation(report,report.mapping,parameters,options.input.origin,options.input.ascertainment=="at-least-one");
    if(detail::CpuBudget::expired()) return no_scored_state();
    const bool fixed_root_partials=infer && ml &&
        report.reconciliation=="none" && options.root_search=="fixed" && !options.search.optimize_branches &&
        !options.memory_limit && (report.model.base=="LG" ||
                                  (report.model.base=="GTR" && options.threads>=8)) &&
        report.model.asrv=="free-rate" && report.model.categories==4 && !report.model.invariant &&
        report.alignment.masks.size()>=8192;
    SequenceLikelihood sequence(report.alignment,substitution,true,infer&&options.search.optimize_branches,
                                0,fixed_root_partials?&tree:nullptr,options.threads);
    if(infer && options.search.optimize_branches && !options.memory_limit &&
       report.alignment.datatype==Datatype::dna && report.model.base=="GTR" &&
       report.model.asrv=="free-rate" && report.model.categories==4 && !report.model.invariant)
        detail::enable_gtr_branch_root_fold(sequence);
    SearchResult result;std::string seed_diagnostics="null",dtlx_initialization="null";
    if (infer) sequence.set_model_fit_workers(options.threads);
    if (options.search.spr_adaptive_fitting) sequence.enable_model_fit_pattern_classes();
    const bool fit_dtlx_categories = infer && ml && report.reconciliation == "DTLX" && constant_undated &&
        options.input.x_rate == "auto" && options.search.optimize_branches &&
        options.search.topology_moves == "spr" && options.root_search == "all" &&
        !options.search.spr_staging && !options.search.spr_expand_on_stall &&
        !options.search.spr_batching && options.search.spr_radius == 0 && !options.search.mad_rooting &&
        !options.memory_limit && !options.max_cpu_seconds && options.threads >= 8 &&
        r4 && report.species_tree.nodes.size() == 1999;
    bool ordinary_eta_zero_boundary = false;
    bool timed_main=false,eta_fitted=false;
    std::size_t main_fits=0,completed_main_fits=0;
    SearchModel search_model{sequence,dtl.get(),eta,{},{}};
    search_model.eta_penalty=options.x_penalty;
    search_model.profile_root_eta=options.root_eta_profile&&ml&&reconciliation_has_x1(report.reconciliation)&&options.input.x_rate=="auto";
    std::unique_ptr<ParameterEstimator> estimator;
    bool screen_r4_starts=infer && r4 && !free_rates_supplied && report.alignment.masks.size()>=1000;
    search_model.probe_distant_tips=ml && screen_r4_starts;
    detail::FreeRateRestart restart_state;
    // Only the large, fixed-eta warm search has shown a long post-split
    // NNI tail. No sequence seeds, boundary or alternate starts participate.
    if(restart && fit_r4_line && report.model.base=="LG" && !options.sequence_seed &&
       options.input.x_rate.starts_with("fixed:") && eta>0 && eta<1 &&
       report.alignment.masks.size()>=8192)
        restart_state.plateau_data=&report.alignment;
    const detail::FreeRateLine free_rate_line{report.model,substitution_parameters,restart?&restart_state:nullptr};
    if(fit_r4_line && !MemoryBudget::current())
        search_model.free_rate_line=&free_rate_line;
    bool first_gtr_start=true;
    ParameterEstimator::StartScreen start_screen;
    const bool screen_start=imported && start_mode=="screen";
    if(ml) {
        estimator=std::make_unique<ParameterEstimator>(report,report.mapping,options.input.origin,options.input.ascertainment=="at-least-one",reconciliation_has_x1(report.reconciliation)&&options.input.x_rate=="auto",substitution_parameters,parameters,dtl,search_model,true,options.rate_optimizer=="analytic");
        if(screen_start) {
            search_model.compare_model_starts=true;
            search_model.fit_initial_substitution=[&](const Tree& tree,JointScore& score,std::size_t& used,std::size_t budget) {
                if(start_screen.external) return true;
                return estimator->screen_model_start(tree,score,used,budget,start_screen);
            };
        } else if(!imported && screen_r4_starts && report.model.base=="GTR" && !MemoryBudget::current() && options.search.optimize_branches &&
           (report.reconciliation=="none" || (report.reconciliation=="DTL" && constant_undated)) &&
           !supplied("--frequencies") && !supplied("--exchangeabilities") &&
           options.substitution.frequencies==SubstitutionParameters{}.frequencies &&
           options.substitution.exchangeabilities==SubstitutionParameters{}.exchangeabilities) {
            search_model.fit_initial_substitution=[&](const Tree& tree,JointScore& score,std::size_t& used,std::size_t budget) {
                if(!first_gtr_start) return true;
                first_gtr_start=false;
                return estimator->screen_gtr_start(tree,score,used,budget);
            };
        }
        if(report.model.base!="JC"||report.model.asrv!="constant"||report.model.invariant) search_model.fit_sequence_parameters=[&](const Tree& t,JointScore& s,std::size_t& n,std::size_t budget) {
            const bool first_screen=screen_r4_starts;
            screen_r4_starts=false;
            if(first_screen && constant_undated && report.reconciliation=="DTL" && !options.dtl_parameters && !options.memory_limit &&
               !estimator->screen_undated_dtl(t,s,n,budget)) return false;
            if (fit_dtlx_categories && ordinary_eta_zero_boundary && first_screen)
                detail::enable_four_category_dtlx_model_fit(sequence);
            const bool ordinary_starts=first_screen && (!imported || !start_screen.used_external);
            return estimator->fit_sequence(t,s,n,budget,first_screen,ordinary_starts);
        };
        search_model.fit_parameters=[&](const Tree& t,JointScore& s,std::size_t& n,std::size_t budget) {
            if(options.conversion_refit) return estimator->fit_reconciliation(t,s,n,budget);
            if(timed_main) ++main_fits;
            const bool complete=estimator->fit(t,s,n,budget);
            if(timed_main && complete) ++completed_main_fits;
            return complete;
        };
    }
    std::unique_ptr<LocalMscGuide> local_guide;double local_profile_seconds=0;
    const LocalMscOptions guide_options{options.local_msc_mean,options.local_msc_windows,std::min<std::size_t>(8192,options.search.max_evaluations/10),96};
    auto prepare_guide=[&]() {
        TimingScope timing(TimingPhase::local_msc);
        const auto begun=std::chrono::steady_clock::now();
        local_guide=std::make_unique<LocalMscGuide>(report.species_tree,report.mapping,report.alignment,guide_options);
        local_profile_seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begun).count();
    };
    if(options.local_msc=="select" || eta_guided) prepare_guide();
    const auto guide_evaluations=local_guide?local_guide->evaluations():0;
    const auto search_cap=options.search.max_evaluations-guide_evaluations;
    if(search_cap<minimum_boundary_evaluations && !options.dtlx_boundary_wall_fraction) fraction.reset();
    if(local_guide && detail::CpuBudget::expired()) return no_scored_state();
    if(fraction && search_cap<minimum_boundary_evaluations)
        unsupported("--dtlx-boundary-wall-fraction requires at least 200 search evaluations after guide work");
    if(options.local_msc=="select") {
        if(local_guide->windows().empty()) unsupported("local MSC selection has no eligible four-species windows");
        search_model.local_msc=local_guide.get();
    }
    LocalMscEtaHint eta_hint;
    if(eta_guided) {
        eta_hint=local_guide->eta_hint();
        search_model.eta_hint=eta_hint.anchor;
        search_model.eta_center=eta_hint.anchor;
        if(eta_regularized) search_model.eta_precision=options.msc_eta_strength*eta_hint.precision_factor();
    }
    if(progress) progress->auxiliary_evaluations(guide_evaluations);
    std::ostringstream budget_stages;
    auto record_stage=[&](std::string_view stage,const SearchOptions& controls,const SearchResult& fitted) {
        if(budget_stages.tellp()>0) budget_stages<<',';
        budget_stages<<"{\"stage\":"<<json_string(std::string(stage))
            <<",\"evaluation_ceiling\":"<<controls.max_evaluations<<",\"round_ceiling\":"<<controls.max_rounds;
        if(options.batch_nni_positive_start_only)
            budget_stages<<",\"nni_batching_enabled\":"<<(controls.nni_batching?"true":"false");
        budget_stages
            <<",\"last_evaluation_allowance\":"<<fitted.evaluation_allowance<<",\"evaluations\":"<<fitted.evaluations
            <<",\"completed_neighborhoods\":"<<fitted.completed_neighborhoods<<",\"completed_rounds\":"<<fitted.completed_rounds
            <<",\"stop_reason\":"<<json_string(fitted.stop_reason)<<'}';
    };
    unsigned spr_scoring_workers=1,root_eta_workers=1;
    auto tracked_search=[&](Tree candidate,SearchModel& model,const SearchOptions& controls,std::string_view stage) {
        ProgressStage scope(stage);
        auto fitted=search_joint(std::move(candidate),model,controls);
        spr_scoring_workers=std::max(spr_scoring_workers,fitted.spr_scoring_workers_used);
        root_eta_workers=std::max(root_eta_workers,fitted.root_eta_workers_used);
        record_stage(stage,controls,fitted);
        return fitted;
    };
    if(infer && !ml && report.reconciliation=="DTLX" && eta>0 && constant_undated &&
       options.root_search=="all" && !options.search.optimize_branches && !options.search.mad_rooting &&
       !options.memory_limit && !MemoryBudget::current() && !supplied("--root-cache-mib") &&
       options.search.root_cache.bytes==RootCacheLimits{}.bytes &&
       options.search.root_cache.entries==RootCacheLimits{}.entries &&
       options.search.inside_cache.bytes==InsideCacheLimits{}.bytes &&
       options.search.inside_cache.entries==InsideCacheLimits{}.entries &&
       report.alignment.datatype==Datatype::dna && report.model.base=="GTR" && free_rate &&
       report.model.categories==4 && !report.model.invariant &&
       report.alignment.masks.size()==10'000 && report.species_tree.nodes.size()==1999 &&
       !tree.unrooted && tree.nodes.size()==2*report.alignment.masks.size()-1 &&
       search_cap>=tree.nodes.size()-1 &&
       std::all_of(tree.nodes.begin(),tree.nodes.end(),[](const auto& node) {
           return node.leaf() || node.children.size()==2;
       })) {
        // One initial evaluation plus the unrooted edges of a binary tree.
        options.search.root_cache={256*1024*1024,16384};
        options.search.prefer_full_dtlx_root_cache=true;
    }
    auto effective_search=options.search;effective_search.max_evaluations=search_cap;
    // Reuse the budgeted full-score callback after a joint fit, before its
    // branch sweep. The restart replaces the scale direction only for this run.
    if(restart) effective_search.freerate_scale_step=true;
    detail::check_positive_start(options,search_cap);
    if(options.batch_nni_positive_start_only) {
        // Leave the primary search and its sequence seed unchanged. Only
        // the positive-eta restart tries NNI groups.
        effective_search.nni_batching=false;
        effective_search.nni_prefit=false;
    }
    effective_search.spr_scoring_workers=options.threads;
    effective_search.parallel_root_profiles=report.reconciliation=="DTLX" && constant_undated &&
        free_rate && report.model.categories==4 && !report.model.invariant &&
        !options.max_cpu_seconds && !options.memory_limit &&
        !supplied("--root-cache-mib") && !supplied("--inside-cache-mib");
    effective_search.batch_fixed_positive_roots=infer && report.reconciliation=="DTLX" &&
        constant_undated && eta>0 && options.input.x_rate!="auto" && options.root_search!="fixed" &&
        !options.search.mad_rooting && !options.max_cpu_seconds && !options.memory_limit &&
        !supplied("--root-cache-mib") && !supplied("--inside-cache-mib") &&
        (report.model.base=="GTR" || report.model.base=="LG") &&
        free_rate && report.model.categories==4 && !report.model.invariant &&
        report.alignment.masks.size()>=8192;
    effective_search.stream_cold_nni_rechecks=infer && options.threads>=8 &&
        !options.max_cpu_seconds && !options.memory_limit && !options.search.optimize_branches &&
        report.reconciliation=="DTLX" && constant_undated && options.input.x_rate=="auto" &&
        options.search.topology_moves=="nni" && options.root_search=="all" && !options.search.mad_rooting &&
        report.alignment.datatype==Datatype::dna && report.model.base=="GTR" && free_rate &&
        report.model.categories==4 && !report.model.invariant;
    effective_search.batch_capped_dtl_root_prefix=report.reconciliation=="DTL" &&
        !options.automatic_evaluations && !options.max_cpu_seconds && !options.max_wall_seconds;
    effective_search.mad_branch_newton=mad_branch_search&&constant_undated&&!options.mad_branch_brent;
    struct SequenceSeed {
        Tree tree;
        std::size_t evaluations;
        std::size_t budget;
    };
    std::optional<SequenceSeed> boundary_seed;
    std::optional<RootEtaProfile> boundary_eta_start;
    // The two stages start from initial_tree with the same sequence-only options.
    // Constant JC has no fitted substitution state. Only the allocated cap can differ.
    const bool cache_boundary_seed = report.reconciliation=="DTLX" && options.input.x_rate=="auto" &&
        report.model.base=="JC" && report.model.asrv=="constant" && !report.model.invariant &&
        !progress && !options.memory_limit;
    auto run_sequence_seed=[&](SearchResult& result,const SearchOptions& stage_search,double seed_initial_eta,bool fit_eta) {
        if(!options.sequence_seed||result.budget_exhausted||detail::CpuBudget::expired()) return;
        const auto first_substitution=substitution_parameters;const auto first_rates=parameters;const double first_eta=search_model.eta;
        auto first_estimator=std::move(estimator);
        const auto first_objective=result.score.objective;std::size_t seed_evaluations=0,physical_seed_evaluations=0,probe_evaluations=0,alternate_evaluations=0;bool improved=false,distinct=false,probe_returns_primary=false,probe_improved=false,budget_skipped=false;
        bool screened_out=false,complete_probe=false;
        std::size_t eta_probe_evaluations=0;
        std::optional<double> probe_gap,admission_margin;
        auto restore=[&](const auto& s,const auto& p,double e) {
            substitution_parameters=s;parameters=p;search_model.eta=e;
            sequence.set_substitution(make_substitution(report.model,report.alignment.datatype,s));
            if(report.reconciliation!="none") dtl=make_reconciliation(report,report.mapping,p,options.input.origin,options.input.ascertainment=="at-least-one");
            search_model.reconciliation=dtl.get();
        };
        const auto remaining=stage_search.max_evaluations-result.evaluations;
        const auto minimum_alternate=std::min<std::size_t>(10000,result.evaluations);
        constexpr std::size_t eta_probe_cap=100;
        if(remaining>=100) {
            restore(first_substitution,initial_rates,seed_initial_eta);
            auto seed_options=stage_search;seed_options.root_search="fixed";seed_options.max_rounds=std::min<std::size_t>(3,stage_search.max_rounds);
            seed_options.automatic_round_allowance=0;
            seed_options.mad_rooting=false;
            seed_options.mad_branch_newton=false;
            seed_options.candidate_refinements=4;seed_options.max_evaluations=std::min<std::size_t>(10000,remaining/3);
            const auto seed=[&]() -> SequenceSeed {
                if(fit_eta && boundary_seed && boundary_seed->budget==seed_options.max_evaluations)
                    return std::move(*boundary_seed);
                auto rooted_initial=initial_tree;
                if(initial_tree.unrooted) {RootCandidates roots(initial_tree);if(!roots.next()) invalid("No root candidates");rooted_initial=roots.tree();}
                ProgressStage stage("sequence_seed");
                auto fitted=search_nni(std::move(rooted_initial),sequence,nullptr,0,seed_options);
                record_stage("sequence_seed",seed_options,fitted);
                physical_seed_evaluations=fitted.evaluations;
                SequenceSeed output{std::move(fitted.tree),fitted.evaluations,seed_options.max_evaluations};
                if(cache_boundary_seed && !fit_eta && (!fraction || !detail::CpuBudget::expired()))
                    boundary_seed=output;
                return output;
            }();
            seed_evaluations=seed.evaluations;
            const auto primary_key=detail::CpuBudget::expired()?std::string{}:RootCandidates::topology_key(result.tree);
            distinct=!primary_key.empty() && RootCandidates::topology_key(seed.tree)!=primary_key;
            if(!detail::CpuBudget::expired()&&distinct&&remaining>seed_evaluations+100) {
                restore(first_substitution,first_rates,first_eta);
                auto probe_options=stage_search;probe_options.root_search=options.root_search;
                probe_options.automatic_round_allowance=0;
                probe_options.topology_moves="nni";probe_options.max_rounds=std::min<std::size_t>(2,stage_search.max_rounds);probe_options.candidate_refinements=4;
                const bool screen=options.screen_sequence_seed;
                // Reserve enough trials for both root and NNI sweeps. A full
                // branch fit can use the entire allowance before any move is tested.
                if(screen) probe_options.optimize_branches=false;
                const auto probe_allowance=screen?std::max<std::size_t>(10000,4*seed.tree.nodes.size()):10000;
                probe_options.max_evaluations=std::min(probe_allowance,(remaining-seed_evaluations)/3);
                SearchModel probe_model{sequence,dtl.get(),first_eta,{},{}};probe_model.eta_penalty=options.x_penalty;probe_model.local_msc=search_model.local_msc;
                probe_model.eta_hint=search_model.eta_hint;probe_model.eta_precision=search_model.eta_precision;probe_model.eta_center=search_model.eta_center;
                const auto probe=tracked_search(seed.tree,probe_model,probe_options,"sequence_seed_probe");probe_evaluations=probe.evaluations;
                result.accepted_moves+=probe.accepted_moves;result.branch_updates+=probe.branch_updates;result.rounds+=probe.rounds;result.root_moves+=probe.root_moves;result.spr_moves+=probe.spr_moves;result.root_candidates+=probe.root_candidates;result.topology_candidates+=probe.topology_candidates;result.rescue_candidates+=probe.rescue_candidates;result.root_eta_evaluations+=probe.root_eta_evaluations;result.local_msc_selected+=probe.local_msc_selected;result.local_msc_selection_rounds+=probe.local_msc_selection_rounds;
                probe_returns_primary=!detail::CpuBudget::expired()&&RootCandidates::topology_key(probe.tree)==primary_key;
                if(probe.score.objective>result.score.objective+1e-8) {result.tree=probe.tree;result.score=probe.score;probe_improved=true;}
                if(screen) {
                    complete_probe=probe.completed_neighborhoods>0&&
                        (!probe.budget_exhausted||probe.completed_neighborhoods==probe_options.max_rounds);
                    if(complete_probe&&std::isfinite(first_objective)&&std::isfinite(probe.starting_objective)&&
                       std::isfinite(probe.score.objective)) {
                        probe_gap=first_objective-probe.score.objective;
                        admission_margin=std::max(1.,2*(probe.score.objective-probe.starting_objective));
                        screened_out=*probe_gap>*admission_margin;
                    } else if(complete_probe && !probe_returns_primary && !fit_eta &&
                              options.max_wall_seconds && options.root_eta_profile && !stage_search.mad_rooting &&
                              report.reconciliation=="DTLX" && constant_undated && options.input.x_rate=="auto" &&
                              first_eta==0. && first_rates.transfer==0. && first_rates.loss==0. &&
                              std::isfinite(first_objective) &&
                              probe.score.objective==-std::numeric_limits<double>::infinity() &&
                              remaining-seed_evaluations-probe_evaluations>=minimum_alternate+eta_probe_cap &&
                              !detail::CpuBudget::expired()) {
                        // A seed impossible at T=L=0 may recover with new rates.
                        // Give the main X search priority only for a verified
                        // gain on the incumbent, preserving the final seed pass.
                        ProgressStage stage("sequence_seed_eta_probe");
                        auto controls=probe_options;
                        controls.max_evaluations=eta_probe_cap;
                        controls.max_rounds=fraction?1:0;
                        SearchResult work;
                        work.evaluation_allowance=controls.max_evaluations;
                        std::optional<ProgressSearch> progress_probe;
                        if(fraction) {
                            work.score=result.score;
                            progress_probe.emplace(work,options.x_penalty>0 || eta_regularized?"penalized_joint_tree":"joint_tree_ml");
                        }
                        const auto profile=profile_root_eta(result.tree,*dtl,result.score,first_eta,
                            options.x_penalty,work.evaluations,controls.max_evaluations,
                            search_model.eta_precision,search_model.eta_center,search_model.eta_hint);
                        work.stop_reason=profile.complete?"profile-complete":
                            (detail::CpuBudget::expired()?detail::CpuBudget::stop_reason():"max-evaluations");
                        record_stage("sequence_seed_eta_probe",controls,work);
                        if(profile.complete) eta_fitted=true;
                        eta_probe_evaluations=work.evaluations;
                        probe_evaluations+=work.evaluations;
                        result.root_eta_evaluations+=work.evaluations;
                        if(profile.complete && profile.eta>0. && profile.score.objective>first_objective+1e-8) {
                            boundary_eta_start=profile;
                            screened_out=true;
                        }
                    }
                }
            }
            // Do not launch a full optional basin with less work than the
            // minimum 10,000-trial pilot (or the actual cheaper primary cost),
            // unless the probe found a gain. A previous full-basin cost can
            // overestimate the cost of a better seed.
            budget_skipped=distinct&&!probe_returns_primary&&!probe_improved&&remaining-seed_evaluations-probe_evaluations<minimum_alternate;
            if(!detail::CpuBudget::expired()&&distinct&&!probe_returns_primary&&!budget_skipped&&!screened_out&&remaining>seed_evaluations+probe_evaluations) {
                restore(first_substitution,initial_rates,seed_initial_eta);
                estimator=std::make_unique<ParameterEstimator>(report,report.mapping,options.input.origin,options.input.ascertainment=="at-least-one",fit_eta,substitution_parameters,parameters,dtl,search_model,true,options.rate_optimizer=="analytic");
                auto alternate_options=stage_search;alternate_options.root_search=options.root_search;alternate_options.max_evaluations=remaining-seed_evaluations-probe_evaluations;
                const auto alternate=tracked_search(seed.tree,search_model,alternate_options,"alternate_seed");alternate_evaluations=alternate.evaluations;
                result.evaluations+=seed_evaluations+probe_evaluations+alternate_evaluations;result.accepted_moves+=alternate.accepted_moves;result.branch_updates+=alternate.branch_updates;
                result.rounds+=alternate.rounds;result.rescue_candidates+=alternate.rescue_candidates;result.root_moves+=alternate.root_moves;result.spr_moves+=alternate.spr_moves;result.root_candidates+=alternate.root_candidates;result.topology_candidates+=alternate.topology_candidates;result.root_eta_evaluations+=alternate.root_eta_evaluations;result.local_msc_selected+=alternate.local_msc_selected;result.local_msc_selection_rounds+=alternate.local_msc_selection_rounds;
                if(alternate.score.objective>result.score.objective+1e-8) {result.tree=alternate.tree;result.score=alternate.score;improved=true;}
                if(alternate.budget_exhausted) {result.budget_exhausted=true;result.stop_reason="alternate-seed-"+alternate.stop_reason;}
            } else result.evaluations+=seed_evaluations+probe_evaluations;
        }
        if(!improved) {restore(first_substitution,first_rates,first_eta);estimator=std::move(first_estimator);}
        std::ostringstream seed_record;seed_record<<std::setprecision(17)<<"{\"enabled\":true,\"sequence_seed_evaluations\":"<<seed_evaluations<<",\"sequence_seed_physical_evaluations\":"<<physical_seed_evaluations<<",\"joint_probe_evaluations\":"<<probe_evaluations<<",\"optional_joint_start_skipped_for_budget_estimate\":"<<(budget_skipped?"true":"false")<<",\"probe_returns_primary_topology\":"<<(probe_returns_primary?"true":"false")<<",\"allocation\":\"fitted_Q_seed_fixed_phi_NNI_probe_skip_redundant_or_below_minimum_pilot\",\"alternate_joint_evaluations\":"<<alternate_evaluations<<",\"distinct_unrooted_topology\":"<<(distinct?"true":"false")<<",\"improved_joint_objective\":"<<((improved||probe_improved)?"true":"false")<<",\"input_seed_objective\":"<<number(first_objective)<<",\"returned_objective\":"<<number(result.score.objective)<<",\"shared_evaluation_cap\":"<<stage_search.max_evaluations<<",\"joint_round_cap_per_start\":"<<stage_search.max_rounds<<",\"sequence_round_cap\":"<<std::min<std::size_t>(3,stage_search.max_rounds);
        if(options.screen_sequence_seed) seed_record<<",\"screened_probe_complete\":"<<(complete_probe?"true":"false")
            <<",\"screened_out\":"<<(screened_out?"true":"false")
            <<",\"probe_objective_gap\":"<<(probe_gap?number(*probe_gap):"null")
            <<",\"probe_admission_margin\":"<<(admission_margin?number(*admission_margin):"null");
        if(eta_probe_evaluations)
            seed_record<<",\"incumbent_eta_evaluations\":"<<eta_probe_evaluations
                       <<",\"prioritized_main_search\":"<<(boundary_eta_start?"true":"false");
        seed_record<<"}";seed_diagnostics=seed_record.str();
        std::ostringstream trace;trace<<std::setprecision(17)<<"{\"schema_version\":\"0.1.0\",\"software_version\":" << json_string(software_version) << ",\"model_id\":\"search-cached-verified\",\"action\":\"sequence-seed-best\",\"evaluation\":"<<result.evaluations<<",\"objective\":"<<number(result.score.objective)<<"}";result.trace.push_back(trace.str());
        };
    if(detail::CpuBudget::expired()) return no_scored_state();
    Json conversion_selection;
    const detail::ConversionAncestry ancestry{report.quality,parameters,search_model.eta,
        options.input.origin,options.input.ascertainment=="at-least-one"};
    const auto* expanded=options.conversion_expanded ? &ancestry : nullptr;
    const detail::ConversionSearch conversion_search{report.species_tree,report.alignment,substitution,report.mapping,
        options.conversion_search,options.conversion_mean_length.value_or(100.),options.conversion_distance.value_or(.01),options.conversion_guide,
        options.conversion_local_nni,search_ancestral ? expanded : nullptr,
        [&](DtlParameters old,double old_eta) {
            parameters=old;
            search_model.eta=old_eta;
            dtl=make_reconciliation(report,report.mapping,parameters,options.input.origin,ancestry.conditioned);
            search_model.reconciliation=dtl.get();
        }};
    if(select_conversion) {
        if(progress) progress->analysis_state("conversion_search",result);
        conversion_selection=conversion_search.run(result,std::move(tree),search_model,effective_search);
        record_stage("conversion_search",effective_search,result);
        if(conversion_selection.contains("workers"))
            spr_scoring_workers=std::max(spr_scoring_workers,unsigned(conversion_selection.at("workers").number()));
    } else if(infer) {
        auto search=effective_search;search.root_search=options.root_search;
        if(ml&&reconciliation_has_x1(report.reconciliation)&&options.input.x_rate=="auto"&&search.max_evaluations>=minimum_boundary_evaluations) {
            // eta=0 is an exact boundary of DTLX. Optimize this feasible
            // incumbent first, within the same total trial budget. The final
            // model remains DTLX, including when the fitted eta is zero.
            search_model.eta=0;search_model.profile_root_eta=false;
            estimator=std::make_unique<ParameterEstimator>(report,report.mapping,options.input.origin,options.input.ascertainment=="at-least-one",false,substitution_parameters,parameters,dtl,search_model,true,options.rate_optimizer=="analytic");
            auto boundary_options=search;boundary_options.max_evaluations=search.max_evaluations*3/4;
            const bool pad_lg_nni=report.reconciliation=="DTLX" && constant_undated &&
                options.threads>=8 && !options.max_cpu_seconds && !options.memory_limit &&
                options.root_eta_profile && !options.sequence_seed && !search.optimize_branches &&
                !search.nni_batching && !search.mad_rooting &&
                search.root_search=="all" && search.topology_moves=="nni" &&
                report.model.base=="LG" && free_rate && report.model.categories==4 && !report.model.invariant &&
                report.alignment.datatype==Datatype::aa && report.alignment.masks.size()==10'000 &&
                report.species_tree.nodes.size()==1999;
            boundary_options.pad_cold_lg_nni_rechecks=pad_lg_nni;
            const bool lg_prefit_profiles = report.reconciliation == "DTLX" && constant_undated &&
                report.model.base == "LG" && free_rate && report.model.categories == 4 && !report.model.invariant &&
                !free_rates_supplied && options.threads >= 8 && !options.max_cpu_seconds && !options.memory_limit &&
                search.optimize_branches && search.root_search == "all" && search.topology_moves == "spr" &&
                !search.spr_staging && !search.spr_expand_on_stall && !search.spr_batching &&
                search.spr_radius == 0 && !search.mad_rooting && !tree.unrooted;
            if (lg_prefit_profiles) detail::set_prefit_lg_branch_profile_avx(sequence, true);
            // The first score precedes the first safe stop in search_joint.
            // Keep the same window through optional seeds and their refits.
            if(fraction) cpu.start_boundary(boundary_deadline);
            ordinary_eta_zero_boundary = true;
            auto incumbent=tracked_search(std::move(tree),search_model,boundary_options,"dtlx_eta0_boundary");
            ordinary_eta_zero_boundary = false;
            if (lg_prefit_profiles) detail::set_prefit_lg_branch_profile_avx(sequence, false);
            run_sequence_seed(incumbent,boundary_options,0,false);
            const bool handoff=fraction && cpu.finish_boundary();
            const auto boundary_work=incumbent.evaluations;
            const double incumbent_objective=incumbent.score.objective;
            if(fraction) {
                boundary_wall["reached"]=handoff;
                boundary_wall["elapsed_seconds"]=cpu.wall_elapsed();
                boundary_wall["boundary_stop_reason"]=incumbent.stop_reason;
                boundary_wall["boundary_evaluations"]=double(boundary_work);
                boundary_wall["boundary_objective"]=std::isfinite(incumbent_objective)?Json(incumbent_objective):Json();
            }
            if(boundary_eta_start) {
                incumbent.score=boundary_eta_start->score;
                search_model.eta=boundary_eta_start->eta;
                incumbent.trace.push_back("{\"schema_version\":\"0.1.0\",\"software_version\":"+json_string(software_version)+
                    ",\"model_id\":\"search-cached-verified\",\"action\":\"sequence-seed-eta-profile\",\"evaluation\":"+
                    std::to_string(incumbent.evaluations)+",\"objective\":"+number(incumbent.score.objective)+"}");
            }
            // A second warmup or one large neighborhood can consume the
            // rest of the run. Try X on the committed tree first. A partial
            // profile is evidence of work only, never a replacement state.
            bool refine_rates=false;
            if(handoff && !boundary_eta_start && !detail::CpuBudget::expired()) {
                ProgressStage stage("dtlx_handoff_eta");
                auto controls=search;
                controls.max_rounds=1;
                // Leave one trial for the ordinary main start and one for a
                // full check of any improving fixed-rate profile.
                controls.max_evaluations=std::min<std::size_t>(100,search_cap-boundary_work-1);
                SearchResult work;
                work.score=incumbent.score;
                work.evaluation_allowance=controls.max_evaluations;
                ProgressSearch observe(work,options.x_penalty>0 || eta_regularized || controls.mad_rooting?
                                       "penalized_joint_tree":"joint_tree_ml");
                const bool default_cache=controls.root_cache.bytes==RootCacheLimits{}.bytes &&
                    controls.root_cache.entries==RootCacheLimits{}.entries;
                const auto profile=detail::profile_handoff_eta(incumbent.tree,*dtl,incumbent.score,options.x_penalty,
                    work.evaluations,controls.max_evaluations-1,search_model.eta_precision,
                    search_model.eta_center,search_model.eta_hint,
                    constant_undated && default_cache ? options.threads : 1,root_eta_workers);
                bool accepted=false;
                if(profile.complete && profile.eta>0. && profile.score.objective>incumbent_objective+1e-8 &&
                   !detail::CpuBudget::expired()) {
                    ++work.evaluations;
                    auto checked=score_tree(incumbent.tree,sequence,dtl.get(),profile.eta,options.x_penalty,
                                            search_model.eta_precision,search_model.eta_center);
                    if(controls.mad_rooting) detail::apply_mad_root_weight(checked,incumbent.tree);
                    if(!std::isfinite(checked.objective) || std::abs(checked.objective-profile.score.objective)>1e-7)
                        throw Error(ExitCode::numerical,"DTLX handoff profile failed score verification");
                    if(checked.objective>incumbent_objective+1e-8) {
                        incumbent.score=work.score=checked;
                        search_model.eta=profile.eta;
                        accepted=true;
                    }
                }
                refine_rates=accepted && default_cache && parameters.transfer>0 && root_eta_workers>=8 &&
                    detail::CpuBudget::global_wall_remaining().value_or(0.)>=30.;
                // A completed but unverified improvement is not a fitted return value.
                eta_fitted=eta_fitted || (profile.complete && (accepted ||
                    (std::isfinite(incumbent_objective) && profile.score.objective<=incumbent_objective+1e-8)));
                work.budget_exhausted=detail::CpuBudget::expired();
                work.stop_reason=work.budget_exhausted?detail::CpuBudget::stop_reason():
                                 profile.complete?"profile-complete":"profile-evaluation-limit";
                record_stage("dtlx_handoff_eta",controls,work);
                incumbent.evaluations+=work.evaluations;
                incumbent.root_eta_evaluations+=profile.evaluations;
                incumbent.trace.push_back("{\"schema_version\":\"0.1.0\",\"software_version\":"+json_string(software_version)+
                    ",\"model_id\":\"search-cached-verified\",\"action\":\"dtlx-handoff-eta\",\"evaluation\":"+
                    std::to_string(incumbent.evaluations)+",\"objective\":"+number(incumbent.score.objective)+"}");
                boundary_wall["profile"]=Json::Object{
                    {"evaluations",double(profile.evaluations)},{"positive_eta_tested",profile.evaluations>=2},
                    {"complete",profile.complete},{"accepted",accepted},
                    {"best_eta",std::isfinite(profile.score.objective)?Json(profile.eta):Json()},
                    {"best_objective",std::isfinite(profile.score.objective)?Json(profile.score.objective):Json()},
                    {"verification_evaluations",double(work.evaluations-profile.evaluations)}};
            }
            if(refine_rates && !detail::CpuBudget::expired() && search_cap-incumbent.evaluations>=200 &&
               loss_model && r4 && options.threads>=8 && !options.max_cpu_seconds && !options.memory_limit &&
               !options.sequence_seed && !options.search.mad_rooting && !search_model.local_msc &&
               !search_model.fit_initial_substitution && options.rate_optimizer=="legacy" &&
               search.optimize_branches && search.root_search=="all" && search.topology_moves=="spr" &&
               search.spr_adaptive_fitting && search.spr_batching && search.spr_radius==0 &&
               !supplied("--root-cache-mib") && !supplied("--inside-cache-mib")) {
                ProgressStage stage("dtlx_handoff_rates");
                auto controls=search;
                controls.max_rounds=1;
                controls.max_evaluations=19;
                SearchResult work;
                work.score=incumbent.score;
                work.evaluation_allowance=controls.max_evaluations;
                ProgressSearch observe(work,options.x_penalty>0?"penalized_joint_tree":"joint_tree_ml");
                const auto fit=detail::refine_handoff_rates(incumbent.tree,work.score,search_model,parameters,
                    dtl,work.evaluations,controls.max_evaluations,options.threads);
                if(work.evaluations) {
                    work.budget_exhausted=detail::CpuBudget::expired();
                    work.stop_reason=work.budget_exhausted?detail::CpuBudget::stop_reason():fit.stop;
                    record_stage("dtlx_handoff_rates",controls,work);
                    incumbent.score=work.score;
                    incumbent.evaluations+=work.evaluations;
                    root_eta_workers=std::max(root_eta_workers,fit.workers);
                    boundary_wall["rate_refinement"]=Json::Object{
                        {"trials",double(fit.trials)},{"verification_evaluations",double(fit.checks)},
                        {"workers",double(fit.workers)},{"accepted",fit.accepted},
                        {"objective",incumbent.score.objective},{"eta",search_model.eta}};
                    incumbent.trace.push_back("{\"schema_version\":\"0.1.0\",\"software_version\":"+json_string(software_version)+
                        ",\"model_id\":\"search-cached-verified\",\"action\":\"dtlx-handoff-rates\",\"evaluation\":"+
                        std::to_string(incumbent.evaluations)+",\"objective\":"+number(incumbent.score.objective)+"}");
                }
            }
            if(detail::CpuBudget::expired()) {
                result=std::move(incumbent);
                result.budget_exhausted=true;result.stop_reason=detail::CpuBudget::stop_reason();
            } else {
                const auto boundary_seed_diagnostics=seed_diagnostics;seed_diagnostics="null";
                search_model.profile_root_eta=options.root_eta_profile;
                search.max_evaluations-=incumbent.evaluations;
                estimator=std::make_unique<ParameterEstimator>(report,report.mapping,options.input.origin,options.input.ascertainment=="at-least-one",true,substitution_parameters,parameters,dtl,search_model,true,options.rate_optimizer=="analytic");
                search_model.batch_inactive_root_eta=report.reconciliation=="DTLX" && constant_undated &&
                    options.threads>=8 && !options.max_cpu_seconds &&
                    report.model.base=="GTR" && free_rate && report.model.categories==4 && !report.model.invariant;
                search.pad_cold_lg_nni_rechecks=pad_lg_nni;
                timed_main=fraction.has_value();
                result=tracked_search(incumbent.tree,search_model,search,"dtlx_main");
                timed_main=false;
                if(fraction) {
                    boundary_wall["main_started"]=true;
                    boundary_wall["main_fits_started"]=double(main_fits);
                    boundary_wall["main_fits_completed"]=double(completed_main_fits);
                }
                search_model.batch_inactive_root_eta=false;
                if(result.score.objective<incumbent.score.objective-1e-8) throw Error(ExitCode::numerical,"DTLX search lost its incumbent");
                for(auto& entry:result.trace) {
                    const auto begin=entry.find("\"evaluation\":")+13,end=entry.find(',',begin);
                    entry.replace(begin,end-begin,std::to_string(std::stoull(entry.substr(begin,end-begin))+incumbent.evaluations));
                }
                result.trace.insert(result.trace.begin(),incumbent.trace.begin(),incumbent.trace.end());
                result.evaluations+=incumbent.evaluations;result.accepted_moves+=incumbent.accepted_moves;result.branch_updates+=incumbent.branch_updates;result.rounds+=incumbent.rounds;
                result.rescue_candidates+=incumbent.rescue_candidates;result.root_moves+=incumbent.root_moves;result.spr_moves+=incumbent.spr_moves;result.root_candidates+=incumbent.root_candidates;result.topology_candidates+=incumbent.topology_candidates;result.root_eta_evaluations+=incumbent.root_eta_evaluations;result.local_msc_selected+=incumbent.local_msc_selected;result.local_msc_selection_rounds+=incumbent.local_msc_selection_rounds;
                // A boundary optimum can be trapped at a different root/topology
                // from a positive-eta basin. Reset the reconciliation rates on
                // either tree and charge one restart to the same overall cap.
                const auto remaining=search_cap-result.evaluations;
                std::size_t positive_evaluations=0;bool positive_improved=false;
                std::string positive_stop;
                if(!detail::CpuBudget::expired()&&!result.budget_exhausted&&remaining>=result.evaluations&&search_model.eta<=1e-5) {
                    const auto kept_substitution=substitution_parameters;const auto kept_rates=parameters;const double kept_eta=search_model.eta;
                    auto kept_estimator=std::move(estimator);
                    parameters=initial_rates;search_model.eta=.2;
                    dtl=make_reconciliation(report,report.mapping,parameters,options.input.origin,options.input.ascertainment=="at-least-one");search_model.reconciliation=dtl.get();
                    estimator=std::make_unique<ParameterEstimator>(report,report.mapping,options.input.origin,options.input.ascertainment=="at-least-one",true,substitution_parameters,parameters,dtl,search_model,true,options.rate_optimizer=="analytic");
                    auto positive_options=effective_search;positive_options.root_search=options.root_search;positive_options.max_evaluations=remaining;
                    if(options.batch_nni_positive_start_only) {
                        positive_options.nni_batching=true;
                        if(report.reconciliation=="DTLX" && search.spr_adaptive_fitting &&
                           search.spr_stop_gain>0 && search.spr_radius==0 && options.threads>=4 &&
                           !options.max_cpu_seconds && !options.memory_limit && !search.mad_rooting)
                            positive_options.restart_incumbent=result.score.objective;
                        positive_options.nni_prefit=options.search.nni_prefit;
                    }
                    const auto& start_tree=options.fitted_positive_start?result.tree:initial_tree;
                    const auto positive=tracked_search(start_tree,search_model,positive_options,"dtlx_positive_start");
                    positive_evaluations=positive.evaluations;
                    if(positive_options.restart_incumbent) positive_stop=positive.stop_reason;
                    result.evaluations+=positive.evaluations;result.accepted_moves+=positive.accepted_moves;result.branch_updates+=positive.branch_updates;result.rounds+=positive.rounds;
                    result.rescue_candidates+=positive.rescue_candidates;result.root_moves+=positive.root_moves;result.spr_moves+=positive.spr_moves;result.root_candidates+=positive.root_candidates;result.topology_candidates+=positive.topology_candidates;result.root_eta_evaluations+=positive.root_eta_evaluations;result.local_msc_selected+=positive.local_msc_selected;result.local_msc_selection_rounds+=positive.local_msc_selection_rounds;
                    positive_improved=positive.score.objective>result.score.objective+1e-8;
                    if(positive_improved) {result.tree=positive.tree;result.score=positive.score;}
                    else {
                        substitution_parameters=kept_substitution;parameters=kept_rates;search_model.eta=kept_eta;
                        sequence.set_substitution(make_substitution(report.model,report.alignment.datatype,substitution_parameters));
                        dtl=make_reconciliation(report,report.mapping,parameters,options.input.origin,options.input.ascertainment=="at-least-one");search_model.reconciliation=dtl.get();estimator=std::move(kept_estimator);
                    }
                    if(positive.budget_exhausted) {result.budget_exhausted=true;result.stop_reason="positive-eta-start-"+positive.stop_reason;}
                    result.trace.push_back("{\"schema_version\":\"0.1.0\",\"software_version\":" + json_string(software_version) + ",\"model_id\":\"search-cached-verified\",\"action\":\"positive-eta-start-best\",\"evaluation\":"+std::to_string(result.evaluations)+",\"objective\":"+number(result.score.objective)+"}");
                }
                dtlx_initialization="{\"policy\":"+json_string(report.reconciliation=="DLX"?"adaptive_full_DL_with_sequence_seed_then_root_eta_profiled_DLX":"adaptive_full_DTL_with_sequence_seed_then_root_eta_profiled_DTLX")+",\"boundary_evaluations\":"+std::to_string(boundary_work)+",\"boundary_evaluation_cap\":"+std::to_string(boundary_options.max_evaluations)+",\"boundary_sequence_seed\":"+boundary_seed_diagnostics+",\"boundary_stop_reason\":"+json_string(incumbent.stop_reason)+",\"boundary_objective\":"+number(incumbent_objective)+",\"positive_start_eta\":0.2,\"positive_start_evaluations\":"+std::to_string(positive_evaluations)
                    +(explicit_positive_tree?",\"positive_start_tree\":"+json_string(options.fitted_positive_start?"fitted":"input"):"")
                    +(positive_stop.empty()?"":",\"positive_start_stop_reason\":"+json_string(positive_stop))+",\"positive_start_improved\":"+(positive_improved?"true":"false")+",\"positive_start_skip_policy\":\"skip_if_eta_positive_or_remaining_less_than_completed_boundary_and_X_cost\",\"shared_evaluation_cap\":"+std::to_string(options.search.max_evaluations)+",\"accuracy_guaranteed\":false}";
            }
        } else result=tracked_search(std::move(tree),search_model,search,"primary_search");
    }
    else {
        result.tree=std::move(tree);
        result.score=score_tree(result.tree,sequence,dtl.get(),eta,options.x_penalty,
                                search_model.eta_precision,search_model.eta_center);
        if(options.search.mad_rooting) detail::apply_mad_root_weight(result.score,result.tree);
        result.evaluations=1;result.stop_reason="fixed-tree-evaluation";
        if((screen_start && !search_model.fit_initial_substitution(result.tree,result.score,result.evaluations,options.search.max_evaluations)) ||
           (estimator && !estimator->fit(result.tree,result.score,result.evaluations,options.search.max_evaluations))) {
            result.budget_exhausted=true;result.stop_reason="max-evaluations";
        }
    }
    if(infer&&ml) run_sequence_seed(result,effective_search,initial_eta,reconciliation_has_x1(report.reconciliation)&&options.input.x_rate=="auto");
    if(guide_evaluations) {
        for(auto& entry:result.trace) {const auto begin=entry.find("\"evaluation\":")+13,end=entry.find(',',begin);entry.replace(begin,end-begin,std::to_string(std::stoull(entry.substr(begin,end-begin))+guide_evaluations));}
        result.evaluations+=guide_evaluations;
    }
    if(detail::CpuBudget::expired() && (!result.budget_exhausted || result.stop_reason.ends_with(detail::CpuBudget::stop_reason()))) {
        result.budget_exhausted=true;result.stop_reason=detail::CpuBudget::stop_reason();
    }
    eta=search_model.eta;substitution=make_substitution(report.model,report.alignment.datatype,substitution_parameters);
    const double ordinary_objective=result.score.objective;
    detail::TerminalNniResult terminal;
    std::string terminal_status="ineligible";
    bool terminal_selected=false;
    if(options.terminal_nni=="off") terminal_status="off";
    else if(terminal_eligible) {
        if(result.budget_exhausted) terminal_status="ordinary_budget_exhausted";
        else if(!std::isfinite(ordinary_objective)) terminal_status="ordinary_infeasible";
        else if(result.tree.nodes.size()==1) terminal_status="singleton";
        else {
            if(progress) progress->analysis_state("terminal_nni",result);
            // Reserve one ordinary-format score for the selected tree. The
            // independent final verifier has its existing, separate allowance.
            const auto available=options.search.max_evaluations-result.evaluations;
            terminal=detail::terminal_nni(result.tree,sequence,substitution,*dtl,eta,
                                          options.search.optimize_branches,available?available-1:0);
            result.evaluations+=terminal.evaluations;
            terminal_status=terminal.exhausted?"budget_exhausted":"complete";
            if(terminal.exhausted) {result.budget_exhausted=true;result.stop_reason=detail::CpuBudget::expired()?detail::CpuBudget::stop_reason():"terminal-nni-budget";}
            if(terminal.tree) {
                result.tree=std::move(*terminal.tree);
                terminal.tree.reset();
                terminal_selected=true;
                result.score=score_tree(result.tree,sequence,dtl.get(),eta,options.x_penalty,
                                        search_model.eta_precision,search_model.eta_center);
                ++result.evaluations;
                if(std::abs(result.score.reconciliation-terminal.log_reconciliation)>1e-7)
                    throw Error(ExitCode::numerical,"Terminal NNI reconciliation disagrees on the returned tree");
            }
        }
    }
    // A fresh final pruning pass validates the best state after all trial model
    // changes. This is a verification evaluation, separate from the search cap.
    const double search_cpu=cpu.elapsed();
    cpu.finish_search();
    const double search_wall=cpu.wall_elapsed();
    const unsigned limit=std::min(detail::max_postsearch_workers,options.threads);
    const bool allow_workers=infer && !MemoryBudget::current() && constant_undated &&
                             report.alignment.masks.size()>=1000;
    const bool ordinary_dtl=report.reconciliation=="DTL";
    unsigned diagnostic_workers=infer && estimator ? detail::postsearch_diagnostic_workers(options.threads,
        MemoryBudget::current()!=nullptr,constant_undated,report.reconciliation,eta,
        report.alignment.masks.size(),report.species_tree.nodes.size()) : 1;
    unsigned verification_workers=1;
    if(allow_workers && dtl && report.species_tree.nodes.size()>=256) {
        const bool dtlx=report.reconciliation=="DTLX";
        if(ordinary_dtl || (dtlx && eta==0)) verification_workers=limit;
        // At positive transfer, parallel dense tiles also shorten the
        // verification on Genoa. Keep its established zero-transfer path.
        else if(dtlx && eta>0 &&
                (parameters.transfer>0 || !detail::reference_lu_prefers_paired_backward())) {
            verification_workers=detail::positive_dtlx_verification_workers(options.threads,
                report.alignment.masks.size(),report.species_tree.nodes.size(),detail::reference_lu_supports_four_workers());
            if(options.threads>=detail::max_dense_verification_workers && report.alignment.masks.size()>=8192 &&
               report.species_tree.nodes.size()>=1999 && parameters.transfer>0 &&
               detail::reference_lu_supports_eight_workers())
                verification_workers=detail::max_dense_verification_workers;
        }
    }
    if(progress) progress->analysis_state("final_verification",result);
    TimingScope verification_timing(TimingPhase::final_verification);
    // Search has finished. Keep metadata for the report, but release its large
    // private pruning/outside buffers before constructing the independent pass.
    sequence.release_workspace();
    std::unique_ptr<ReconciliationBackend> final_dtl;double final_difference=0;
    { // The fresh sequence backend is needed only by final score verification.
    TimingScope verification_sequence_timing(TimingPhase::verification_sequence_setup);
    std::size_t verification_block=0;
    if(!options.memory_limit && report.alignment.masks.size()>=1000 && report.model.asrv=="free-rate" &&
       report.model.categories==4 && !report.model.invariant && (report.model.base=="GTR" || report.model.base=="LG")) {
        // Bound the independent verifier's site workspace. The remaining
        // patterns are returned in the same global summation order.
        constexpr std::size_t partial_bytes=512ULL*1024*1024;
        const auto sites=partial_bytes/report.alignment.masks.size()/substitution.states/4/sizeof(double);
        verification_block=std::bit_floor(std::max<std::size_t>(1,sites));
    }
    SequenceLikelihood final_sequence(report.alignment,substitution,false,false,verification_block);
    verification_sequence_timing.finish();
    {TimingScope phase(TimingPhase::verification_reconciliation_setup);
    if(dtl) final_dtl=make_reconciliation(report,report.mapping,parameters,options.input.origin,options.input.ascertainment=="at-least-one",true);}
    TimingScope verification_score_timing(TimingPhase::verification_scoring);
    auto verified=[&] {
        detail::VerificationWorkers reference_scope(verification_workers);
        return score_tree(result.tree,final_sequence,final_dtl.get(),eta,options.x_penalty,
                          search_model.eta_precision,search_model.eta_center);
    }();
    if(options.search.mad_rooting) detail::apply_mad_root_weight(verified,result.tree);
    verification_score_timing.finish();
    if(std::isfinite(verified.objective)!=std::isfinite(result.score.objective)) throw Error(ExitCode::numerical,"Cached and full final score disagree on feasibility");
    if(std::isfinite(verified.objective)&&std::isfinite(result.score.objective)&&std::abs(verified.objective-result.score.objective)>1e-7) throw Error(ExitCode::numerical,"Returned search state failed final score verification (dated: reduce --dated-max-step)");
    final_difference=verified.reconciliation-result.score.reconciliation;
    result.score=verified;
    if(select_conversion && std::isfinite(verified.objective)) {
        const auto replay=conversion_search.mixture(result.tree,verified,true);
        if(std::abs(verified.objective+replay-conversion_selection.at("selection_joint").number())>1e-7)
            throw Error(ExitCode::numerical,"Final conversion mixture disagrees with search score");
        report.warnings.emplace_back("Tree selected by conversion_search.selection_joint. The scores object evaluates the ordinary DTLX model on this tree.");
    }
    }
    verification_timing.finish();
    const double verification_cpu=cpu.elapsed()-search_cpu;
    const double verification_wall=cpu.wall_elapsed()-search_wall;
    const auto solver_stats=dtl?dtl->linear_solver_statistics():LinearSolverStatistics{};
    const auto cache_stats=dtl?dtl->cache_statistics():ReconciliationCacheStatistics{};
    const bool feasible=std::isfinite(result.score.objective);
    // The verified state survives an interrupted report. Discard its
    // optional work and staging files before rendering the partial record.
    auto publish=[&](int interrupted) {
    auto check_report=[&] {if(interrupts && !interrupted) interrupts->check_report();};
    if(interrupted) {
        if(!feasible) {
            std::cerr<<"aioi: interrupted without a feasible incumbent\n";
            return interrupted;
        }
        result.stop_reason=interrupted==130?"SIGINT":"SIGTERM";
        report.warnings.emplace_back("Search interrupted. Independently verified partial fit only. Post-search diagnostics and support were omitted.");
        options.root_support=false;
        options.traceback_mode="off";
        options.x_posterior.reset();
        options.x_root_mixture=options.x_scope_profile=options.x_scope_nni=false;
        options.copy_background=options.beta_profile=false;
        options.conversion_profile=options.ancestral_conversion=options.recurrent_conversion=false;
        options.write_model.reset();
    }
    if(progress && !interrupted) progress->analysis_state("root_support",result);
    LossRootWeights loss_weights;
    const bool need_weights=sampling_plan.prepare_roots(report,result,parameters,eta,circulation,interrupted!=0);
    if(need_weights && memory_budget) {
        memory_budget->check_peak();
        memory_budget->admit_support(detail::support_baseline(*memory_budget),
            detail::support_mul(4096,result.tree.nodes.size()));
    }
    std::optional<detail::EdgeLogLikelihoods> sequence_root_scores;
    const bool score_report=circulation && (options.root_support || need_weights);
    double confirmed=-std::numeric_limits<double>::infinity();
    detail::DirectionalFits directional_fits;
    if(!interrupted && (terminal_selected || (score_report && !alternative && homogeneous)) && final_dtl && feasible)
        sequence_root_scores=detail::final_circulation_roots(result.tree,sequence.compressed_patterns(),
            substitution,result.score.sequence,score_report && !alternative ? options.root_cycles : 1,confirmed);
    if(score_report && final_dtl && feasible && (!homogeneous || options.root_model=="synonymous-cycle"))
        sequence_root_scores=detail::mixture_roots(result.tree,sequence.compressed_patterns(),substitution,
                                                   result.score.sequence,options.root_cycles);
    else if(score_report && alternative && final_dtl && feasible)
        sequence_root_scores=detail::directional_roots(result.tree,sequence.compressed_patterns(),options.root_model=="unrest",directional_fits);
    if(terminal_selected && !interrupted) {
        if(!std::isfinite(confirmed) || std::abs(confirmed-terminal.log_sequence)>1e-7)
            throw Error(ExitCode::numerical,"Terminal NNI sequence likelihood failed final verification");
        std::ostringstream trace;
        trace<<std::setprecision(17)<<"{\"schema_version\":\"0.1.0\",\"software_version\":" << json_string(software_version) << ",\"model_id\":\"search-cached-verified\",\"action\":\"terminal-nni\",\"evaluation\":"
             <<result.evaluations<<",\"objective\":"<<number(result.score.objective)
             <<",\"selection_objective\":"<<number(terminal.joint)<<"}";
        result.trace.push_back(trace.str());
    }
    auto root_support=(options.root_support || need_weights) && final_dtl && feasible
        ?detail::conditional_roots(result.tree,*final_dtl,eta,options.search.mad_rooting,options.root_support,
                           (need_weights || (loss_model && explicit_circulation)) ? &loss_weights : nullptr,options.root_evidence,
                           circulation && sequence_root_scores ? &*sequence_root_scores : nullptr,options.root_cycles,options.root_model,directional_fits,
                           constant_undated && (report.reconciliation=="DL" || report.reconciliation=="DTL" || report.reconciliation=="DTLX"),
                           verification_workers):detail::RootSupportReport{};
    const int code=interrupted?interrupted:!feasible?4:result.budget_exhausted?6:0;
    check_report();
    if(options.local_msc=="diagnostic"&&!local_guide) prepare_guide();
    const auto local_diagnostics=local_guide?local_guide->diagnostics(result.tree,options.local_msc=="off"?"eta-"+options.msc_eta:options.local_msc):"null";
    const auto eta_diagnostics=eta_guided?eta_hint.json(options.msc_eta,options.msc_eta_strength):"null";
    std::optional<std::size_t> primary_x;
    std::string representative="null",latent="null",traceback="",document="null";
    if(options.traceback_mode!="off"&&feasible) {
        const auto trace_start=std::chrono::steady_clock::now();
        const auto& mapping=report.mapping;
        const auto history=traceback_history(report.species_tree,report.quality,mapping,parameters,
            options.input.origin,options.input.ascertainment=="at-least-one",result.tree,eta);
        primary_x=history.blocks.size();
        const auto replay=replay_history(report.species_tree,report.quality,mapping,parameters,
            options.input.origin,options.input.ascertainment=="at-least-one",result.tree,eta,history);
        const double difference=std::max({std::abs(replay.log_unconditional-history.log_unconditional),
            std::abs(replay.log_ascertainment_correction-history.log_correction),std::abs(replay.log_weight-history.log_weight)});
        const double tolerance=1e-10*std::max(1.0,std::abs(history.log_weight));
        if(!std::isfinite(difference)||difference>tolerance||history.log_weight>result.score.reconciliation+tolerance)
            throw Error(ExitCode::numerical,"Representative failed independent replay or summed-weight bound");
        document=history_document_json(report.species_tree,result.tree,history,parameters,options.input.origin,
            options.input.ascertainment=="at-least-one",eta,report.reconciliation);
        {
            auto wire=detail::parse_history_json(document);
            auto& trees=std::get<Json::Array>(std::get<Json::Object>(wire.value).at("trees").value);
            std::get<Json::Object>(trees[0].value)["branch_length_unit"]=report.species_units;
            document.clear();
            std::ostringstream formatted(std::move(document));
            formatted.exceptions(std::ios::badbit|std::ios::failbit);
            detail::write_document(formatted,wire);
            document=std::move(formatted).str();
        }
        // Preserve the legacy DL derivation and its own tie rule. Its dense
        // table is built only after the compact history engine is released.
        if(report.reconciliation=="DL")
            representative=dl_derivation_json(dynamic_cast<const UndatedDtl&>(*final_dtl)
                .traceback_dl(result.tree,48000000),report.species_tree);

        latent=json_string(canonical_newick(history.latent_tree,false));
        const double duration=std::chrono::duration<double>(std::chrono::steady_clock::now()-trace_start).count();
        traceback=",\"traceback\":{\"mode\":\"viterbi_derivation\",\"state\":\"returned_tree_and_fixed_final_fitted_parameters\",\"independent_verifier\":\"independent_polynomial_extinction_ordered_events_and_X1_replay\",\"replayed_log_weight\":"+number(replay.log_weight)+",\"max_absolute_replay_difference\":"+number(difference)+",\"verification_tolerance\":"+number(tolerance)+",\"seconds\":"+number(duration)+",\"is_posterior_support\":false}";
    }
    std::string event_decision="null";
    check_report();
    if(events_enabled&&feasible&&!interrupted) {
        event_decision=event_decision_json(report.species_tree,report.quality,report.mapping,parameters,
            options.input.origin,options.input.ascertainment=="at-least-one",result.tree,eta,report.reconciliation,options.x_penalty,options.event_decision);
    }
    // Use the independent backend for the optional fixed-tree profile.
    // Release it before the primary estimator's rate diagnostics.
    Json scope_profile,scope_nni,conversion;
    const Json infeasible_profile=Json::Object{{"status",std::string("infeasible")}};
    Json root_mixture,copy_background,beta_profile,x_posterior;
    if(options.x_posterior) {
        if(progress) progress->analysis_state("x1_posterior",result);
        x_posterior=detail::x1_posterior(result.tree,report.mapping,dynamic_cast<const UndatedDtl&>(*final_dtl),
            x_prior,options.x_draws.value_or(256),options.loss_support_seed,primary_x);
    }
    if(options.x_root_mixture) {
        if(progress) progress->analysis_state("x1_root_mixture",result);
        if(options.beta_profile) beta_profile=detail::x1_beta_profile(result.tree);
        if(options.copy_background) copy_background=detail::x1_copy_background(result.tree);
        root_mixture=detail::x1_root_mixture(dynamic_cast<const UndatedDtl&>(*final_dtl),result.tree);
    }
    if(options.x_scope_profile) {
        if(feasible) {
            if(progress) progress->analysis_state("x1_scope_profile",result);
            const auto& backend=dynamic_cast<const UndatedDtl&>(*final_dtl);
            detail::X1Point point;
            scope_profile=detail::profile_x1_scopes(backend,result.tree,eta,result.score.reconciliation,&point);
            if(options.x_scope_nni) {
                if(progress) progress->analysis_state("x1_scope_nni",result);
                scope_nni=detail::x1_scope_nni(backend,result.tree,report.alignment,substitution,
                                               result.score.sequence,point,scope_profile);
            }
        } else scope_profile=scope_nni=infeasible_profile;
    }
    final_dtl.reset();
    if(options.conversion_profile) {
        if(feasible) {
            if(progress) progress->analysis_state("conversion_profile",result);
            conversion=detail::conversion_profile(result.tree,report.alignment,substitution,report.mapping,
                result.score.sequence,result.score.reconciliation,options.conversion_mean_length.value_or(100.),
                options.conversion_distance.value_or(.01));
        } else conversion=infeasible_profile;
    }
    Json ancestral;
    if(options.ancestral_conversion) {
        if(feasible) {
            if(progress) progress->analysis_state("ancestral_conversion_profile",result);
            ancestral=detail::ancestral_conversion_profile(result.tree,report.species_tree,report.alignment,
                substitution,report.mapping,result.score.sequence,options.conversion_mean_length.value_or(100.),
                options.conversion_distance.value_or(.01),expanded);
        } else ancestral=infeasible_profile;
    }
    Json recurrent;
    if(options.recurrent_conversion) {
        if(feasible) {
            if(progress) progress->analysis_state("recurrent_conversion_profile",result);
            recurrent=detail::recurrent_conversion_profile(result.tree,report.species_tree,report.alignment,
                substitution,report.mapping,result.score.sequence,options.conversion_mean_length.value_or(100.),
                options.conversion_distance.value_or(.01),expanded);
        } else recurrent=infeasible_profile;
    }
    check_report();
    auto [loss_support,event_support,sampling]=sampling_plan.report_calls(
        report,result,parameters,eta,loss_weights,explicit_circulation,interrupted!=0,progress.get());
    check_report();
    if(progress && !interrupted) progress->analysis_state("parameter_diagnostics",result);
    std::string parameter_diagnostics="null";
    if(estimator && !interrupted) {
        parameter_diagnostics=options.max_cpu_seconds
            ?estimator->diagnostics(result.tree,diagnostic_workers)
            :detail::cli_parameter_diagnostics(*estimator,result.tree,options.threads,&diagnostic_workers);
    }
    check_report();
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    TimingScope output_timing(TimingPhase::output);
    const auto rss=process_peak_bytes();
    struct utsname machine{};uname(&machine);
    std::ostringstream out;out<<std::setprecision(17);
    spr_scoring_workers=std::max(spr_scoring_workers,sequence.nni_rescore_workers_used());
    const bool mad=options.search.mad_rooting;
    const std::string model_id="baseline:"+std::string(report.alignment.datatype==Datatype::dna?"DNA":codon?"CODON":"AA")+":"+report.model.text+":"+report.reconciliation+":"+report.dtl_mode+":"+report.undated_branch_model+":X1"+(mad?":mad":"");
    out<<"{\"schema_version\":\"0.1.0\",\"software_version\":" << json_string(software_version) << ",\"software_name\":\"aioi\",\"git_commit\":null,\"model_id\":"<<json_string(model_id)<<",\"status\":"<<json_string(interrupted?"interrupted":code==0?"success":code==6?"budget_exhausted":"failed")<<",\"exit_code\":"<<code<<",\"output_contract\":\"baseline-partial\",\"inputs\":"<<input_records_json(report.input_files);
    if(imported) {
        out<<",\"initial_model\":{\"source\":"<<json_string(options.initial_model_file?"file":"inline")
           <<",\"text\":"<<json_string(*options.initial_model)<<",\"mode\":"<<json_string(start_mode)
           <<",\"frequency_source\":"<<json_string(report.model.base=="LG"?"LG":"alignment_unambiguous")
           <<",\"selected\":"<<json_string(start_screen.used_external?"external":"ordinary");
        if(report.model.base=="GTR") out<<",\"frequencies\":"<<array(options.substitution.frequencies)
            <<",\"exchangeabilities\":"<<array(options.substitution.exchangeabilities);
        if(screen_start) out<<",\"screen\":{\"evaluations\":"<<start_screen.trials
            <<",\"complete\":"<<(start_screen.complete?"true":"false")
            <<",\"ordinary_log_sequence\":"<<(start_screen.ordinary?number(*start_screen.ordinary):"null")
            <<",\"external_log_sequence\":"<<(start_screen.external?number(*start_screen.external):"null")<<"}";
        out<<"}";
    }
    std::optional<std::string> model_line;
    if(options.write_model) {
        if(feasible) model_line=detail::format_model_start(report.model,substitution_parameters,substitution);
        out<<",\"model_export\":{\"path\":"<<json_string(options.write_model->string())
           <<",\"status\":"<<json_string(model_line?"written":feasible?"zero_category_rate":"infeasible")<<"}";
        if(!model_line) {
            if(!options.prefix && feasible) unsupported("Cannot export a zero FreeRate category. Use --prefix to save the native result.");
            std::cerr<<"No model exported: "<<(feasible?"zero FreeRate category":"infeasible estimate")<<"\n";
        }
    }
    const auto fitted_begin=out.view().size()+1;
    out<<",\"model\":{\"datatype\":"<<json_string(datatype_name(report.alignment.datatype))<<",\"substitution\":"<<json_string(report.model.text)<<",\"parameter_mode\":"<<json_string(options.parameter_mode)<<",\"criterion\":"<<json_string(mad?"mad_weighted_joint_tree":eta_regularized?"local_MSC_empirical_eta_penalty":options.x_penalty>0?"explicit_eta_penalty":"ml")<<",\"x_penalty\":"<<number(options.x_penalty)<<",\"eta_penalty_formula\":\"-lambda*eta_unnormalized\",\"frequencies\":"<<array(substitution.frequencies)<<",\"exchangeabilities\":"<<array(report.alignment.datatype==Datatype::dna?substitution_parameters.exchangeabilities:substitution.empirical_exchangeabilities)<<",\"kappa\":"<<(report.alignment.datatype==Datatype::aa?"null":number(substitution_parameters.kappa))<<(codon?",\"omega\":"+number(substitution_parameters.omega)+",\"codon_composition\":"+array(substitution_parameters.codon_composition)+",\"frequency_source\":"+json_string(supplied("--codon-frequencies")?"supplied":"empirical_unambiguous_half_count"):"")<<",\"gamma_shape\":"<<(free_rate?"null":number(substitution_parameters.gamma_shape))<<",\"invariant_fraction\":"<<(report.model.invariant?number(substitution_parameters.invariant_fraction):"0")<<",\"category_rates\":"<<array(substitution.rates)<<",\"category_weights\":"<<array(substitution.weights)<<",\"reconciliation\":"<<json_string(report.reconciliation)<<",\"dtl_mode\":"<<json_string(dtl?report.dtl_mode:"none")<<",\"discordance_model\":"<<json_string(reconciliation_has_x1(report.reconciliation)?"X1":"none")<<",\"eta\":"<<(reconciliation_has_x1(report.reconciliation)?number(eta):"null")<<",\"observation_mode\":"<<json_string(report.quality.observation_mode=="complete-assumption"?"complete-assumption":"species-probabilities")<<",\"ascertainment\":"<<json_string(options.input.ascertainment)<<",\"species_units\":"<<json_string(report.species_units)<<",\"coalescent_lengths_used\":false,\"origin\":{\"mode\":"<<json_string(options.input.origin)<<",\"includes_root_ancestor_branch\":true},\"dtl_parameters\":{\"semantics\":"<<json_string(report.dtl_mode=="dated"?"rates_per_time":"undated_dimensionless_propensities")<<",\"duplication\":"<<number(parameters.duplication)<<",\"transfer\":"<<number(parameters.transfer)<<",\"loss\":"<<number(parameters.loss)<<"}},\"scores\":{\"feasible\":"<<(feasible?"true":"false")<<",\"log_sequence\":"<<number(result.score.sequence)<<",\"log_reconciliation\":"<<number(result.score.reconciliation)<<",\"log_ascertainment_correction\":"<<number(result.score.ascertainment_correction)<<",\"log_parameter_prior\":"<<number(result.score.parameter_prior)
       <<(mad?",\"log_mad_root_weight\":"+number(result.score.log_mad_root_weight):"")<<",\"objective_value\":"<<number(result.score.objective)<<",\"objective_kind\":"<<json_string((mad||eta_regularized||options.x_penalty>0)?"penalized_joint_tree":dtl?"joint_tree_ml":"sequence_ml")<<"}";
    const auto fitted_end=out.view().size();
    out
       <<",\"search\":{\"seed\":0,\"exhaustive\":false,\"stop_reason\":"<<json_string(result.stop_reason)<<",\"evaluations\":"<<result.evaluations<<",\"accepted_moves\":"<<result.accepted_moves<<",\"branch_updates\":"<<result.branch_updates<<",\"rounds\":"<<result.rounds<<",\"root_search_mode\":"<<json_string(infer?options.root_search:"fixed")<<",\"root_scan\":\"all_edges_when_enabled\",\"topology_moves\":"<<json_string(infer?options.search.topology_moves:"none")<<",\"nni_batching_enabled\":"<<(options.search.nni_batching?"true":"false")<<(options.batch_nni_positive_start_only?",\"nni_batching_policy\":\"positive-start\"":"")<<",\"nni_prefit_enabled\":"<<(options.search.nni_prefit?"true":"false")<<",\"spr_batching_enabled\":"<<(options.search.spr_batching?"true":"false")<<(options.search.spr_stop_gain>0?",\"spr_stop_gain\":"+number(options.search.spr_stop_gain):"")<<(options.search.spr_batching?",\"spr_batching_policy\":"+json_string(options.search.spr_adaptive_fitting?"greedy_recheck_each_addition":"disjoint_paths"): "")<<",\"spr_staging_enabled\":"<<((options.search.spr_staging||options.search.spr_expand_on_stall)?"true":"false")<<(options.search.spr_expand_on_stall?",\"spr_staging_mode\":"+json_string(options.search.spr_adaptive_fitting?"radius4-adaptive":"radius4-then-full"):"")<<",\"spr_radius\":"<<options.search.spr_radius<<",\"candidate_refinements\":"<<options.search.candidate_refinements<<",\"root_moves\":"<<result.root_moves<<",\"spr_moves\":"<<result.spr_moves<<",\"root_candidates\":"<<result.root_candidates<<",\"root_eta_profile_enabled\":"<<(search_model.profile_root_eta?"true":"false")<<",\"root_eta_evaluations\":"<<result.root_eta_evaluations<<",\"topology_candidates\":"<<result.topology_candidates<<",\"stall_rescue_candidates\":"<<result.rescue_candidates<<",\"branch_optimizer\":"<<json_string(sequence.backend()=="aioi-native-double-shared"?"single_edge_analytic_Newton_Brent_fallback_verified_by_native_root":"single_edge_analytic_Newton_Brent_fallback_verified_by_BEAGLE")<<",\"local_msc_selected_extra\":"<<result.local_msc_selected<<",\"local_msc_selection_rounds\":"<<result.local_msc_selection_rounds<<",\"local_msc_profile_evaluations_charged\":"<<guide_evaluations<<",\"candidate_shortlist\":"<<json_string(options.conversion_local_nni?(options.conversion_guide?"joint_masked_and_local_nni":"joint_and_local_nni"):options.conversion_guide?"joint_and_masked_recipient_top_k_conversion_rescore":select_conversion?"ordinary_joint_top_k_conversion_rescore":options.local_msc=="select"?"joint_top_k_plus_sequence4_reconciliation4_localMSC4_stall_full_branch_union32_8_8":options.search.spr_adaptive_fitting?"joint_top_k_plus_sequence4_reconciliation4_exploratory4_stall_full_branch_union8_3_3":"joint_top_k_plus_sequence4_reconciliation4_exploratory4_stall_full_branch_union32_8_8")<<",\"parameter_schedule\":"<<json_string(select_conversion?(options.conversion_refit?"conversion_dtl_eta_refit":options.search.optimize_branches?"fixed_conversion_branch_sweeps":options.search.topology_moves=="spr"?"fixed_conversion_spr":"fixed_conversion_nni"):options.search.spr_adaptive_fitting?"one_initial_sweep_each_side_refit_every_third_improving_round":report.alignment.datatype==Datatype::aa?"initial_AA_ASRV_fit_fixed_DTL_warmup_then_alternating_ml":"initial_DNA_fit_fixed_DTL_warmup_then_alternating_ml")<<",\"parameter_warmup_round_cap\":5,\"final_verification_evaluations\":1,\"cache\":"<<json_string(report.dtl_mode=="dated"?"full_time_function_recomputation_no_inside_cache":"dependency_keyed_partials_shared_species_context_bounded_F_and_raw_B")<<",\"branch_trial_bounds\":[0,10],\"initialized_branches\":"<<initialized<<"},\"runtime\":{\"seconds\":"<<number(seconds)<<",\"peak_rss_bytes\":"<<rss<<",\"system\":"<<json_string(machine.sysname)<<",\"machine\":"<<json_string(machine.machine)<<",\"threads\":"<<std::max({diagnostic_workers,verification_workers,sequence.model_fit_workers_used(),sequence.branch_rescore_workers_used(),spr_scoring_workers,root_eta_workers})<<",\"threads_requested\":"<<options.threads<<",\"spr_scoring_workers\":"<<spr_scoring_workers<<",\"model_fit_workers\":"<<sequence.model_fit_workers_used()<<",\"model_fit_pattern_classes\":"<<(sequence.model_fit_pattern_classes_used()?"true":"false")<<",\"backend\":"<<json_string(sequence.backend())<<",\"sites\":"<<report.alignment.sites<<",\"patterns\":"<<sequence.pattern_count()<<",\"species\":"<<report.species_tree.leaf_labels().size()<<",\"sequences\":"<<report.alignment.masks.size()<<"},\"solver\":{\"extinction_residual\":"<<(dtl&&report.dtl_mode=="undated"?number(dtl->extinction_residual()):"null")<<",\"mean_progeny_spectral_radius_upper_bound\":"<<(dtl&&report.dtl_mode=="undated"?number(dtl->finite_process_bound()):"null")<<",\"final_reconciliation_verifier\":"<<json_string(dtl?(report.dtl_mode=="dated"?"fresh_RK4_Hermite_half_step":"fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums"):"none")<<",\"optimized_recipient_policy\":"<<json_string(report.dtl_mode=="dated"?"epoch_contemporaneous_uniform_excluding_self_zero_hazard_if_none":"legacy_initialization_and_small_species_positive_sibling_exceptions_ge32_species")<<",\"nni_candidate_policy\":\"ordered_stream_lazy_move_materialization\",\"linear_solver_policy\":"<<json_string(report.dtl_mode=="dated"?"RK4_cubic_Hermite":"tree_elimination_large_species_certified_Neumann_same_equation_LU_fallback_exact_zero_transfer_postorder")<<",\"current_parameter_generation_solves\":{\"iterative\":"<<solver_stats.iterative<<",\"dense\":"<<solver_stats.dense<<",\"triangular\":"<<solver_stats.triangular<<",\"structured\":"<<solver_stats.structured<<",\"max_iterations\":"<<solver_stats.max_iterations<<"},\"current_parameter_generation_cache\":{\"subtree_hits\":"<<cache_stats.subtree_hits<<",\"raw_join_hits\":"<<cache_stats.raw_join_hits<<",\"joins\":"<<cache_stats.joins<<",\"clears\":"<<cache_stats.clears<<",\"lru_evictions\":"<<cache_stats.lru_evictions<<",\"entries\":"<<cache_stats.entries<<",\"accounted_bytes\":"<<cache_stats.bytes<<",\"entry_limit\":"<<options.search.inside_cache.entries
       <<",\"effective_entry_limit\":"<<cache_stats.effective_entry_limit
       <<",\"accounting_limit_bytes\":"<<options.search.inside_cache.bytes<<"},\"root_directional_cache\":{\"policy\":\"scoped_lazy_directed_edges_exact_eta_generation\",\"hits\":"<<cache_stats.directional_hits<<",\"stores\":"<<cache_stats.directional_stores<<",\"evictions\":"<<cache_stats.directional_evictions<<",\"peak_accounted_bytes\":"<<cache_stats.directional_peak_bytes<<",\"entry_limit\":"<<options.search.root_cache.entries<<",\"accounting_limit_bytes\":"<<options.search.root_cache.bytes<<"},\"ascertainment_probability\":"<<(dtl?number(dtl->ascertainment_probability()):"null")<<"},\"arguments\":[";
    for(std::size_t i=0;i<options.arguments.size();++i) {if(i) out<<",";out<<json_string(options.arguments[i]);}
    out<<"],\"time_metadata\":"<<(report.time?time_metadata_json(*report.time,report.species_tree):"null")<<",\"undated_branch_model\":"<<json_string(report.undated_branch_model)<<",\"numerical_reconciliation\":"<<(dtl?dtl->numerical_diagnostics():"null")<<",\"final_reconciliation_log_difference\":"<<number(final_difference);
    if(report.undated_branch_model=="scaled") out<<",\"species_branch_weights\":"<<array(substitution_branch_weights(report.species_tree));
    if(memory_budget) {
        memory_budget->check_peak();
        memory_budget->admit_support(detail::support_baseline(*memory_budget),path_bytes);
        out<<",\"memory\":"<<memory_budget->plan().json();
    }
    if(fraction) out<<",\"dtlx_boundary_wall\":"<<Json(boundary_wall).dump();
    if(restart) out<<",\"freerate_restart\":{\"attempted\":"<<(restart_state.attempted?"true":"false")
                   <<",\"evaluations\":"<<unsigned(restart_state.evaluated)
                   <<",\"accepted\":"<<(restart_state.accepted?"true":"false")<<"}";
    if(restart_state.pairs)
        out<<",\"r4_plateau\":{\"pairs\":"<<restart_state.pairs<<",\"evaluations\":"<<restart_state.checks
           <<",\"accepted\":"<<restart_state.jumps<<",\"gain\":"<<number(restart_state.gain)
           <<",\"seconds\":"<<number(restart_state.seconds)<<"}";
    if(infer) out<<",\"search_budget\":{\"evaluation_mode\":"<<json_string(options.automatic_evaluations?"automatic":"fixed")
        <<",\"round_mode\":"<<json_string(options.automatic_rounds?"automatic":"fixed")
        <<",\"evaluation_ceiling\":"<<options.search.max_evaluations<<",\"round_ceiling_per_start\":"<<options.search.max_rounds
        <<",\"leaf_based_allowance\":"<<options.search.automatic_round_allowance<<",\"stages\":["<<budget_stages.str()<<"]}";
    if(x1) {
        const auto policy=options.input.x_rate=="auto" ? "copy_tree_ml" : "fixed";
        out<<",\"x1_diagnostics\":"<<Json(Json::Object{
            {"represented_species",double(represented_species)},{"requested_rate",requested.input.x_rate},
            {"eta_policy",std::string(policy)},{"eta_estimated",ml && options.input.x_rate=="auto" && (eta_fitted || (estimator && estimator->eta_fitted()))},
            {"eta_at_upper_bound",eta==1.},{"species_triplet_possible",represented_species>=3}}).dump();
        if(represented_species==1)
            report.warnings.emplace_back("All mapped copies belong to one species. X1 can reflect copy-tree shape alone. Eta does not estimate a gene conversion rate.");
        else if(eta>0 && represented_species<3)
            report.warnings.emplace_back("Fewer than three mapped species. X1 blocks cannot resolve a species triplet.");
        if(eta==1. && options.input.x_rate=="auto")
            report.warnings.emplace_back("X1 eta reached its upper bound. Inspect within-species and overlapping copy blocks before interpreting discordance.");
    }
    if(options.x_posterior) out<<",\"x1_posterior\":"<<x_posterior.dump();
    if(options.beta_profile) out<<",\"x1_beta_profile\":"<<beta_profile.dump();
    if(options.copy_background) out<<",\"x1_copy_background\":"<<copy_background.dump();
    if(options.x_root_mixture) out<<",\"x1_root_mixture\":"<<root_mixture.dump();
    if(options.x_scope_profile) out<<",\"x1_scope_profile\":"<<scope_profile.dump();
    if(options.x_scope_nni) out<<",\"x1_scope_nni\":"<<scope_nni.dump();
    if(options.recurrent_conversion) out<<",\"recurrent_conversion_profile\":"<<recurrent.dump();
    if(select_conversion) out<<",\"conversion_search\":"<<conversion_selection.dump();
    if(options.ancestral_conversion) out<<",\"ancestral_conversion_profile\":"<<ancestral.dump();
    if(options.conversion_profile) out<<",\"conversion_profile\":"<<conversion.dump();
    if(events_enabled) out<<",\"event_inference\":"<<event_decision;
    out<<",\"terminal_nni\":";
    const auto terminal_start=out.view().size();
    out<<"{\"requested\":"<<json_string(options.terminal_nni)<<",\"status\":"<<json_string(terminal_status)
       <<",\"applied\":"<<(terminal_selected?"true":"false")<<",\"evaluations\":"<<terminal.evaluations
       <<",\"sweeps\":"<<terminal.sweeps<<",\"neighbors\":"<<terminal.neighbors<<",\"moves\":"<<terminal.moves
       <<",\"ordinary_objective\":"<<number(ordinary_objective)
       <<",\"initial_best_root_joint\":"<<(terminal_selected?number(terminal.initial_joint):"null")
       <<",\"selection_joint\":"<<(terminal_selected?number(terminal.joint):"null")
       <<",\"log_sequence_circulation\":"<<(terminal_selected?number(terminal.log_sequence):"null")<<"}";
    const auto terminal_record=loss_model?parse_json(std::string(out.view().substr(terminal_start))):Json{};
    out<<",\"seed_diagnostics\":"<<seed_diagnostics<<",\"dtlx_initialization\":"<<dtlx_initialization<<",\"parameter_diagnostics\":"<<parameter_diagnostics<<",\"root_support\":";
    // The root array can be gigabytes. Keep its owned buffer and write the short
    // prefix and suffix separately instead of copying it through another stream.
    auto record_prefix=std::move(out).str();
    out.str({});
    out<<",\"local_msc\":"<<local_diagnostics<<",\"msc_eta\":"<<eta_diagnostics<<",\"local_msc_profile_seconds\":"<<local_profile_seconds<<",\"warnings\":[\"Bounded local ML/branch optimization and heuristic NNI/SPR/root search; a global optimum is not certified.\",\"Undated DL/DLX/DTL/DTLX representative traceback is opt-in; histories marginalize nonobserved sides and are not posterior support. Checkpoint/resume and the full inference output contract remain pending.\",\"Candidate refinement uses joint/sequence/reconciliation/exploratory shortlists. Conditional parameter slices hold other values fixed and are not confidence intervals.\"";
    if(eta_guided) out<<","<<json_string("Local MSC eta anchor is a single-edge surrogate, not an exact X1 projection or ILS rate. Regularization is an explicit data-dependent empirical penalty, not a posterior or independent likelihood.");
    if(repaired_zero_branches)
        out<<","<<json_string("Initialized "+std::to_string(repaired_zero_branches)+
                              " zero-length gene branches to 1e-5 because their connected tips had incompatible DNA states.");
    for(const auto& warning:report.warnings) if(warning.find("M0")==std::string::npos) out<<","<<json_string(warning);
    out<<"],\"substitution_Q\":"<<array(substitution.q)<<",\"outputs\":{\"gene_tree_newick\":"<<json_string(canonical_newick(result.tree))<<",\"latent_tree\":"<<latent<<",\"representative_reconciliation\":";
    // Both fields can refer to the same large document. Stream the owned
    // strings directly instead of growing the record by two more copies.
    const auto before_documents=std::move(out).str();
    out.str({});
    out<<"}"<<traceback;
    if(dtl&&feasible&&report.dtl_mode=="undated"&&report.undated_branch_model=="constant") {
        const auto state=fixed_history_state(report.species_tree,result.tree,report.quality,report.mapping,parameters,
            options.input.origin,options.input.ascertainment=="at-least-one",eta,report.reconciliation,
            result.score.reconciliation,report.species_units).dump();
        const auto state_hash=sha256(state);
        out<<",\"reconciliation_state\":"<<state<<",\"reconciliation_state_sha256\":"<<json_string(state_hash);
        if(loss_model) {
            const auto fields=parse_json("{"+record_prefix.substr(fitted_begin,fitted_end-fitted_begin)+"}");
            const Json args=Json::Array(options.arguments.begin(),options.arguments.end());
            const auto stages=infer?parse_json("["+budget_stages.str()+"]"):Json{};
            const detail::FitOutcome outcome{double(code),result.stop_reason,double(result.evaluations),
                double(result.accepted_moves),double(result.branch_updates),stages,terminal_record};
            const auto digest=detail::fit_digest(state_hash,model_id,outcome,parse_json(input_records_json(report.input_files)),
                args,fields.at("model"),fields.at("scores"),parse_json(array(substitution.q)),sampling);
            out<<",\"support_fit_sha256\":"<<json_string(digest);
        }
    }
    out<<"}\n";
    auto record=std::move(out).str();
    if(options.max_cpu_seconds) {
        const double total_cpu=cpu.elapsed();
        record.erase(record.size()-2);
        record+=",\"cpu_budget\":{\"limit_seconds\":"+number(*options.max_cpu_seconds)
            +",\"search_seconds\":"+number(search_cpu)+",\"search_wall_seconds\":"+number(search_wall)
            +",\"overshoot_seconds\":"+number(std::max(0.,search_cpu-*options.max_cpu_seconds))
            +",\"verification_seconds\":"+number(verification_cpu)
            +",\"post_verification_through_report_seconds\":"+number(total_cpu-search_cpu-verification_cpu)
            +",\"through_report_seconds\":"+number(total_cpu)+"}}\n";
    }
    if(options.max_wall_seconds) {
        const double total_wall=cpu.wall_elapsed();
        record.erase(record.size()-2);
        record+=",\"wall_budget\":{\"limit_seconds\":"+number(*options.max_wall_seconds)
            +",\"search_seconds\":"+number(search_wall)
            +",\"overshoot_seconds\":"+number(std::max(0.,search_wall-*options.max_wall_seconds))
            +",\"verification_seconds\":"+number(verification_wall)
            +",\"through_report_seconds\":"+number(total_wall)+"}}\n";
    }

    const detail::FileWriter write_record=[&](std::ostream& stream) {
        stream<<record_prefix;
        root_support.write(stream);
        stream<<before_documents<<(report.reconciliation=="DL"?representative:document)
              <<",\"reconciliation_document\":"<<document;
        auto write_report=[&](const char* key,const Json& report_value) {
            if(report_value.null()) return;
            stream<<','<<json_string(key)<<':';
            detail::write_document(stream,report_value);
        };
        write_report("observable_event_support",event_support);
        write_report("observable_loss_support",loss_support);
        write_report("support_sampling",sampling);
        if(memory_budget) memory_budget->check_peak();
        stream<<record;
    };
    if(interrupted) {
        const auto target=prefix.recovery();
        auto exclude=target.reserved_for_analysis();
        for(const auto* suffix:{".diagnostics.json",".search.jsonl",".species_quality.used.tsv"})
            exclude.emplace_back(target.data(suffix));
        const auto path=target.data(".run.json");
        detail::write_streamed_output_bundle({
            {target.data(".gene_tree.nwk"),[&](std::ostream& out){out<<canonical_newick(result.tree)<<'\n';}},
            {path,write_record}},target.lock(),false,inputs,exclude);
        std::cerr<<"aioi: interrupted, verified partial fit saved to "<<path<<"\n";
        if(progress) progress->finish(result,code);
        return code;
    }
    if(options.prefix) {
        const auto newick=canonical_newick(result.tree)+"\n";
        std::ostringstream table;
        table<<std::setprecision(17)<<"species\tsource\tdetection_prob\tselected_from\n";
        for(const auto& [label,item]:report.quality.species)
            table<<label<<'\t'<<item.source<<'\t'<<item.detection<<'\t'<<item.selected_from<<'\n';
        const auto quality_text=std::move(table).str();
        std::string trace;for(const auto& entry:result.trace) trace+=entry+"\n";
        std::vector<detail::StreamedOutputFile> files{{prefix.data(".gene_tree.nwk"),message(newick)},
            {prefix.data(".species_quality.used.tsv"),message(quality_text)},{prefix.data(".search.jsonl"),message(trace)},
            {prefix.data(".diagnostics.json"),write_record}};
        const auto diagnostics=files.size()-1;
        if(options.write_model) {
            files.push_back({*options.write_model,std::nullopt});
            if(model_line) files.back().contents=message(*model_line);
        }
        // The run marker and diagnostics are identical. Render and compress
        // large root and history arrays just once for both gzip files.
        if(prefix.gzip) files.push_back({prefix.data(".run.json"),detail::StagedCopy{diagnostics}});
        else files.push_back({prefix.data(".run.json"),write_record});
        detail::write_streamed_output_bundle(files,prefix.lock(),options.force,inputs,reserved,nullptr,check_report);
    } else if(model_line) {
        write_output_bundle({{*options.write_model,*model_line}},options.write_model->string()+".writer-lock",options.force,inputs);
    }
    write_record(std::cout);
    if(options.profile_timing) std::cout.flush();
    output_timing.finish();run_timing.finish();
    write_timing();
    if(progress) progress->finish(result,code);
    return code;
    };
    if(!interrupts) return publish(0);
    return interrupts->publish(publish);
} catch(const std::filesystem::filesystem_error& error) {
    throw Error(ExitCode::resource,error.what());
}
}
