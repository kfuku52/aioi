#include "support_source.hpp"
#include "analysis_sampling.hpp"
#include "root_support.hpp"
#include "aioi/detail/support_memory.hpp"
#include <algorithm>
#include <cmath>

namespace aioi::detail {
namespace {
using Edge=std::pair<NodeId,NodeId>;

void probability(double observed,double expected) {
    if(observed<0 || observed>1 || (expected==0)!=(observed==0) ||
       std::abs(observed-expected)>1e-9*expected)
        invalid("Saved root probability disagrees with edge evidence");
}

void log_score(const Json& observed,double expected) {
    if(observed.null()!=!std::isfinite(expected) ||
       (!observed.null() && std::abs(observed.number()-expected)>1e-7))
        invalid("Saved root score disagrees with fitted tree");
}

// Internal IDs need not survive inference. Join diagnostics by the canonical
// rooted split, and use the ordered saved tree's endpoints for allocation.
LossRootWeights verify_roots(const SupportSource& saved,const VerifiedFit& fit,const RootPolicy& policy,
                             bool need_weights) {
    const auto& source=saved.settings;
    const auto& roots=saved.record.at("root_support");
    const bool mad=source.search.mad_rooting,profile=policy.profile;
    if(roots.null()==(source.root_support && !saved.interrupted()))
        invalid("Saved root diagnostics disagree with source settings");
    const bool unrest=profile && source.root_model=="unrest";
    // With diagnostics off, a prior directional run contains no sampling
    // weights. A bound UNREST inventory is the only available evidence
    // when the per-edge fitted parameters were not reported.
    if(roots.null() && (!need_weights || (policy.directional && (!saved.bound || unrest || saved.interrupted()))))
        return {};
    const auto& data=fit.data;
    const auto& gene=fit.gene;
    if(const auto* budget=MemoryBudget::current()) {
        const auto& plan=budget->plan();
        auto bytes=support_add(plan.reconciliation,support_mul(4096,gene.nodes.size()));
        for(const auto* role:{"gene_tree","species_tree","mapping"})
            bytes=support_add(bytes,support_mul(16,data.input_files.at(role).decoded_bytes));
        if(profile) {
            // Pattern compression, two directional pattern maps and
            // messages per edge, transition caches and matrix powers.
            const auto nodes=gene.nodes.size(),states=fit.substitution.states;
            const auto patterns=static_cast<std::size_t>(saved.record.at("runtime").at("patterns").number());
            const auto cells=support_mul(nodes,patterns);
            const auto matrices=support_mul(support_add(128,support_mul(6,nodes)),support_mul(states,states));
            bytes=support_add(bytes,support_mul(matrices,sizeof(double)));
            bytes=support_add(bytes,support_mul(cells,policy.homogeneous && !policy.alternative?
                256:support_add(512,support_mul(64,states))));
        }
        budget->admit_support(support_baseline(*budget),bytes);
    }
    // Generate edge evidence from the verified alignment and fitted model.
    // Only UNREST needs parameters from individual diagnostic rows.
    EdgeLogLikelihoods sequences;
    Patterns patterns;
    if(profile) {
        patterns=compress_patterns(data.alignment);
        const double reversible=saved.record.at("scores").at("log_sequence").number();
        if(!policy.homogeneous || source.root_model=="synonymous-cycle")
            sequences=mixture_roots(gene,patterns,fit.substitution,reversible,source.root_cycles);
        else if(!policy.alternative) {
            double confirmed;
            sequences=final_circulation_roots(gene,patterns,fit.substitution,reversible,source.root_cycles,confirmed);
        } else if(!unrest) {
            DirectionalFits unused;
            sequences=directional_roots(gene,patterns,false,unused);
        }
        MemoryBudget::poll();
    }
    std::map<Edge,const Json*> records;
    const std::string sequence_key="log_sequence_"+(source.root_model=="nq.pfam"?std::string("nq_pfam"):
        source.root_model=="synonymous-cycle"?std::string("synonymous_cycle"):source.root_model);
    if(!roots.null()) {
        const bool cycles=profile && source.root_model=="circulation";
        if(roots.at("kind").string()!=root_report_kind(mad,profile,source.root_evidence,source.root_model) ||
           roots.contains("circulation_cycles")!=cycles || roots.contains("root_model")!=(profile && !cycles) ||
           (cycles && roots.at("circulation_cycles").number()!=source.root_cycles) ||
           (profile && !cycles && roots.at("root_model").string()!=source.root_model) ||
           roots.at("parameter_uncertainty_integrated").boolean() || roots.at("is_bootstrap_support").boolean())
            invalid("Inconsistent saved root evidence");
        const auto& rows=roots.at("roots").array();
        RootCandidates candidates(gene);
        if(rows.size()!=candidates.size() || roots.at("diagnostic_evaluations").number()!=double(rows.size()))
            invalid("Incomplete saved root inventory");
        std::map<std::string_view,const Json*> by_tree;
        for(const auto& row:rows) {
            if(!by_tree.emplace(row.at("gene_tree_newick").string(),&row).second ||
               row.contains("event_sampling_weight")!=profile || row.contains("log_mad_root_weight")!=mad ||
               row.contains("unrest_relative_rates")!=unrest)
                invalid("Inconsistent root inventory");
            for(const auto& [key,value]:row.object())
                if(key.starts_with("log_sequence_") && (!profile || key!=sequence_key))
                    invalid("Unexpected root sequence evidence");
        }
        while(candidates.next()) {
            MemoryBudget::poll();
            const auto& candidate=candidates.tree();
            const auto& ends=candidate.nodes[candidate.root].children;
            const Edge edge=ends.empty()?Edge{gene.root,gene.root}:Edge(std::minmax(ends[0],ends[1]));
            const auto match=by_tree.find(canonical_newick(candidate,false));
            if(match==by_tree.end()) invalid("Saved diagnostic root is not a fitted tree edge");
            records.emplace(edge,match->second);
            if(unrest) {
                const auto& values=match->second->at("unrest_relative_rates").array();
                if(!values.empty() && values.size()!=12) invalid("Wrong UNREST rate count");
                std::vector<double> rates;
                for(const auto& rate:values) rates.push_back(rate.number());
                sequences.emplace(edge,fixed_unrest_score(candidate,patterns,rates));
            }
            if(profile) log_score(match->second->at(sequence_key),sequences.at(edge));
            by_tree.erase(match);
        }
    }

    // Use the producer's distinct diagnostic and feasible-root normalizations.
    UndatedDtl verifier(data.species_tree,data.quality,data.mapping,fit.rates,source.input.origin,
                        source.input.ascertainment=="at-least-one",false,false,
                        RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
    RootEvidenceMap checked;
    LossRootWeights weights;
    conditional_roots(gene,verifier,fit.eta,mad,false,&weights,source.root_evidence,
                      sequences.empty()?nullptr:&sequences,source.root_cycles,source.root_model,{},true,1,&checked);
    if(roots.null()) return weights;
    if(checked.size()!=records.size()) invalid("Incomplete verified root inventory");
    double entropy=0,total=0,sampling_total=0;
    std::size_t returned=0;
    for(const auto& [edge,item]:records) {
        const auto& row=*item;
        const auto& evidence=checked.at(edge);
        if(row.at("returned_root").boolean()!=evidence.returned) invalid("Incorrect returned root");
        log_score(row.at("log_reconciliation"),evidence.reconciliation);
        if(mad) log_score(row.at("log_mad_root_weight"),evidence.prior);
        const double weight=row.at("weight").number();
        probability(weight,evidence.diagnostic);
        if(profile) probability(row.at("event_sampling_weight").number(),evidence.sampling);
        if(weight>0) entropy-=weight*std::log(weight);
        if(evidence.returned) ++returned;
        if(evidence.returned && roots.at("returned_root_weight").number()!=weight)
            invalid("Inconsistent returned root probability");
        // Preserve the producer's exact rounding across node renumbering.
        weights.at(edge)=profile?row.at("event_sampling_weight").number():weight;
        total+=weight;
        sampling_total+=weights.at(edge);
    }
    if(returned!=1 || std::abs(total-1)>1e-10 || std::abs(sampling_total-1)>1e-10)
        invalid("Incomplete saved root probabilities");
    const double normalized=records.size()>1?entropy/std::log(double(records.size())):0.;
    if(std::abs(roots.at("entropy").number()-entropy)>1e-10 ||
       std::abs(roots.at("normalized_entropy").number()-normalized)>1e-10)
        invalid("Inconsistent saved root entropy");
    return weights;
}

void verify_calls(const Json& report,bool events,bool sampled,const AnalysisOptions& options) {
    const double draws=double(options.loss_support_draws);
    if(report.at("threshold").number()!=.35 || report.at("seed").number()!=options.loss_support_seed ||
       report.at("draws_requested").number()!=draws || report.at("draws_completed").number()!=(sampled?draws:0.) ||
       (events && report.at("kinds").string()!=(options.supported_events==SupportedEvents::dx?"DX":"DT2X")) ||
       (events && report.contains("sample_mean_counts")!=sampled))
        invalid("Saved support disagrees with source sampling settings");
    for(const auto& call:report.at("calls").array()) {
        const auto votes=call.at("votes").number(),support=call.at("support").number();
        if(!sampled || votes<1 || votes>draws || std::floor(votes)!=votes || support<.35 || support!=votes/draws)
            invalid("Invalid saved support votes");
        if(events) {
            const auto& feature=call.at("feature").array();
            if(feature.empty()) invalid("Empty saved event");
            const auto& kind=feature.front().string();
            if((kind!="D" && kind!="X" && !(kind=="T2" && options.supported_events==SupportedEvents::dtx)) ||
               feature.size()!=(kind=="D"?3:5) || call.contains("x1_scope")!=(kind=="X"))
                invalid("Unexpected saved event type");
        } else {
            const auto occurrence=call.at("occurrence").number();
            if(occurrence<1 || std::floor(occurrence)!=occurrence ||
               call.at("gene_clade").array().empty() || call.at("species_clade").array().empty())
                invalid("Invalid saved empty boundary");
        }
    }
}

void verify_sampling(const SupportSource& saved,const VerifiedFit& fit,const RootPolicy& policy,
                     const Json& sampling) {
    const auto& source=saved.settings;
    const auto& outputs=saved.record.at("outputs");
    const AnalysisSampling plan(source,true,!saved.bound);
    const bool complete=std::all_of(fit.data.quality.species.begin(),fit.data.quality.species.end(),
                                   [](const auto& entry){return entry.second.detection==1;});
    const bool losses=!complete || fit.rates.loss>0;
    const bool calls=source.supported_events!=SupportedEvents::off &&
        (fit.rates.duplication>0 || fit.eta>0 || (source.supported_events==SupportedEvents::dtx && fit.rates.transfer>0));
    const auto conditioning=support_conditioning(source.mix_loss_roots,source.search.mad_rooting);
    const auto& loss=outputs.at("observable_loss_support");
    const auto& event=outputs.at("observable_event_support");
    const bool unavailable=loss.at("status").string()=="unavailable" || event.at("status").string()=="unavailable";
    if(loss.at("status").string()=="unavailable" && event.at("status").string()=="unavailable" &&
       loss.at("reason").string()!=event.at("reason").string())
        invalid("Inconsistent reasons for unavailable sampling");
    for(bool events:{false,true}) {
        const auto& report=events?event:loss;
        const bool disabled=!source.loss_support_draws || (events && source.supported_events==SupportedEvents::off);
        const bool skipped=saved.interrupted() || !plan.enabled() || (unavailable && (events || losses));
        const auto& status=report.at("status").string();
        if(status!=(disabled?"disabled":skipped?"unavailable":"ok"))
            invalid("Saved support status disagrees with source settings");
        if(disabled) {
            if(report.object().size()!=1) invalid("Unexpected fields in disabled support");
        } else if(skipped) {
            const auto& reason=report.at("reason").string();
            const bool resource=(reason=="Loss support exceeds the 2048 species-node limit" &&
                                 fit.data.species_tree.nodes.size()>2048) ||
                (calls && reason==json_size_error) ||
                reason=="Event decision expression ceiling exceeded" ||
                reason=="Loss-support sampling recursion limit reached" ||
                reason=="Event posterior path ceiling exceeded; no draws discarded";
            if(report.object().size()!=2 ||
               (saved.interrupted()?reason!="interrupted":!plan.enabled()?reason!="sampling_workspace_outside_memory_plan":
                plan.required() || !resource))
                invalid("Inconsistent unavailable support");
        } else {
            if(report.at("conditioning").string()!=conditioning || report.contains("root_evidence")!=policy.directional ||
               (policy.directional && report.at("root_evidence").string()!=support_evidence(source)) ||
               (!events && report.at("complete_detection").boolean()!=complete))
                invalid("Inconsistent saved support conditioning");
            verify_calls(report,events,events?calls:losses,source);
        }
    }
    const bool active=source.loss_support_draws && !unavailable;
    const bool sampled=active && (calls || losses);
    const bool weights_only=policy.directional && !sampled && !saved.interrupted();
    if(!saved.bound) return;
    const bool recorded=active || weights_only;
    if(sampling.null()==recorded) invalid("Inconsistent saved sampling inventory");
    if(sampling.null()) return;
    if(sampling.contains("rng")!=active) invalid("Inconsistent saved sampling RNG");
    const auto method=[&](const Json& report,bool sampled_kind) {
        const auto& status=report.at("status").string();
        return status=="ok"?std::string(sampled_kind?"sampled":"analytical_empty"):status;
    };
    const double draws=double(source.loss_support_draws);
    const bool allocated=weights_only || (sampled && source.mix_loss_roots);
    if(sampling.at("roots").string()!=(source.mix_loss_roots?"mixed":"fixed") ||
       sampling.at("allocation").string()!=(weights_only?"weights_only_preorder_v1":!sampled?"none":
                                          source.mix_loss_roots?"systematic_preorder_v1":"returned_root") ||
       sampling.at("draws_requested").number()!=draws || sampling.at("seed").number()!=source.loss_support_seed ||
       sampling.at("histories_drawn").number()!=(sampled?draws:0.) ||
       sampling.at("loss_denominator").number()!=(active && losses?draws:0.) ||
       sampling.at("event_denominator").number()!=(active && calls?draws:0.) ||
       sampling.at("loss_method").string()!=method(loss,losses) ||
       sampling.at("event_method").string()!=(source.supported_events==SupportedEvents::off?"disabled":method(event,calls)) ||
       sampling.at("root_allocations").array().empty()==allocated ||
       (active && sampling.at("rng").string()!="mt19937_64"))
        invalid("Inconsistent sampling conditions or denominators");
}

LossRootWeights saved_weights(const Json& sampling,const VerifiedFit& fit,const LossRootWeights& verified) {
    LossRootWeights weights;
    const auto& tree=fit.gene;
    const auto& rows=sampling.at("root_allocations").array();
    if(rows.size()!=(tree.nodes.size()==1?1:tree.nodes.size()-2)) invalid("Wrong allocation count");
    for(const auto& row:rows) {
        if(row.array().size()!=4) invalid("Invalid saved root allocation");
        auto index=[&](std::size_t i) {
            const auto x=row.array()[i].number();
            if(x<0 || x>=double(tree.nodes.size()) || std::floor(x)!=x) invalid("Invalid saved edge");
            return static_cast<NodeId>(x);
        };
        const auto a=index(0),b=index(1);
        const Edge edge=std::minmax(a,b);
        const double p=row.array()[2].number();
        if(!weights.emplace(edge,p).second) invalid("Duplicate saved edge");
        if(!verified.empty()) {
            const auto it=verified.find(edge);
            if(it==verified.end()) invalid("Missing verified edge");
            probability(p,it->second);
        }
    }
    const auto expected=root_weight_rows(tree,weights,static_cast<std::size_t>(sampling.at("histories_drawn").number()),
                                         static_cast<std::uint32_t>(sampling.at("seed").number()));
    for(std::size_t i=0;i<rows.size();++i)
        for(std::size_t j=0;j<4;++j)
            if(rows[i].array()[j].number()!=expected[i].array()[j].number())
                invalid("Inconsistent saved systematic allocation");
    return weights;
}
}

ReplaySampling replay_sampling(const SupportSource& saved,const VerifiedFit& fit,const AnalysisOptions& requested) {
    const auto& source=saved.settings;
    const auto& run=saved.record;
    const auto& outputs=run.at("outputs");
    const Json empty;
    const auto& sampling=outputs.contains("support_sampling")?outputs.at("support_sampling"):empty;
    const auto policy=root_policy(source,fit.data);
    const bool directional=policy.directional;
    verify_sampling(saved,fit,policy,sampling);
    auto options=requested;
    auto supplied=[&](std::string key) {
        return std::find(options.arguments.begin()+2,options.arguments.end(),key)!=options.arguments.end();
    };
    if(!supplied("--event-support")) options.supported_events=source.supported_events;
    if(!supplied("--support-roots") && !supplied("--loss-support-roots"))
        options.mix_loss_roots=source.mix_loss_roots;
    if(!supplied("--support-seed") && !supplied("--loss-support-seed"))
        options.loss_support_seed=source.loss_support_seed;
    if(!supplied("--support-draws") && !supplied("--loss-support-draws") && source.loss_support_draws)
        options.loss_support_draws=source.loss_support_draws;
    if(directional && (!source.mix_loss_roots || !options.mix_loss_roots))
        unsupported("Directional evidence requires mixed roots");
    const bool inventory=!sampling.null() && !sampling.at("root_allocations").array().empty();
    if(const auto* budget=MemoryBudget::current();budget && inventory)
        budget->admit_support(support_baseline(*budget),support_mul(4096,fit.gene.nodes.size()));
    auto weights=verify_roots(saved,fit,policy,inventory || options.mix_loss_roots);
    if(inventory) weights=saved_weights(sampling,fit,weights);
    // Older profiles have no allocation table. A complete checked
    // event_sampling_weight column still identifies the exact distribution.
    if(directional && weights.empty())
        unsupported("Directional source lacks verified event sampling weights");
    const bool reuse=options.mix_loss_roots && (inventory || !run.at("root_support").null());
    if(!options.mix_loss_roots) weights.clear();
    return {options.supported_events,options.loss_support_draws,options.loss_support_seed,
            options.mix_loss_roots,directional,reuse,std::move(weights)};
}
}
