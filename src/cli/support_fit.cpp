#include "support_source.hpp"
#include "analysis_settings.hpp"
#include "aioi/parameters.hpp"
#include "aioi/detail/mad_rooting.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/history_io.hpp"
#include <cmath>

namespace aioi::detail {
namespace {
namespace fs=std::filesystem;

void close_score(double a,double b,const std::string& name,double tolerance=1e-8) {
    if(!std::isfinite(a) || !std::isfinite(b) || std::abs(a-b)>tolerance)
        invalid("Saved fit disagrees with "+name);
}

Substitution verify_substitution(const Json& run,const ValidationReport& report,const AnalysisOptions& source,
                                 const DtlParameters& start,bool no_parameter_trials) {
    const auto& m=run.at("model");
    auto numbers=[](const Json& items) {
        std::vector<double> v;
        for(const auto& item:items.array()) v.push_back(item.number());
        return v;
    };
    const auto type=report.alignment.datatype;
    SubstitutionParameters p;
    if(type==Datatype::dna) {
        p.frequencies=numbers(m.at("frequencies"));
        p.exchangeabilities=numbers(m.at("exchangeabilities"));
    }
    if(type!=Datatype::aa) p.kappa=m.at("kappa").number();
    if(type==Datatype::codon) {
        p.codon_composition=numbers(m.at("codon_composition"));
        p.omega=m.at("omega").number();
    }
    p.invariant_fraction=m.at("invariant_fraction").number();
    if(p.invariant_fraction<0 || p.invariant_fraction>=1 || (!report.model.invariant && p.invariant_fraction!=0))
        invalid("Unexpected invariant fraction");
    if(report.model.asrv=="free-rate") {
        const auto& rates=m.at("category_rates").array();
        const auto& weights=m.at("category_weights").array();
        if(rates.size()!=weights.size() || rates.size()!=std::size_t(report.model.categories)+report.model.invariant ||
           !m.at("gamma_shape").null()) invalid("Invalid FreeRate categories");
        for(std::size_t i=report.model.invariant?1:0;i<rates.size();++i) {
            p.free_rate_rates.push_back(rates[i].number()*(1-p.invariant_fraction));
            p.free_rate_weights.push_back(weights[i].number()/(1-p.invariant_fraction));
        }
    } else p.gamma_shape=m.at("gamma_shape").number();
    // A fixed run uses the original inputs directly. This also preserves
    // the producer's exact normalization of supplied category vectors.
    auto fixed=initial_substitution(source,report,false);
    auto substitution=make_substitution(report.model,type,fixed);
    if(source.parameter_mode=="ml") prepare_ml_start(report,fixed,&start);
    const bool locked=source.parameter_mode=="fixed" || no_parameter_trials;
    if(!locked) substitution=make_substitution(report.model,type,p);
    auto verify=[&](const Json& expected,const std::vector<double>& actual) {
        const auto& values=expected.array();
        if(values.size()!=actual.size()) invalid("Inconsistent saved substitution dimensions");
        for(std::size_t i=0;i<values.size();++i) {
            const auto value=values[i].number();
            if((value==0)!=(actual[i]==0) || (value<0)!=(actual[i]<0))
                invalid("Invalid saved substitution support");
            close_score(value,actual[i],"substitution parameters",1e-11*std::max(1.,std::abs(actual[i])));
        }
    };
    verify(m.at("frequencies"),substitution.frequencies);
    if(type!=Datatype::dna) verify(m.at("exchangeabilities"),substitution.empirical_exchangeabilities);
    verify(m.at("category_rates"),substitution.rates);
    verify(m.at("category_weights"),substitution.weights);
    verify(run.at("substitution_Q"),substitution.q);
    // Parameters ignored by a generator still have a defined saved value.
    if((type==Datatype::aa && !m.at("kappa").null()) ||
       (type!=Datatype::aa && (locked || (type!=Datatype::codon && report.model.base!="HKY")) && p.kappa!=fixed.kappa) ||
       (type==Datatype::dna && (locked || report.model.base!="GTR") && p.exchangeabilities!=fixed.exchangeabilities) ||
       (report.model.asrv!="free-rate" && (locked || report.model.asrv!="gamma") && p.gamma_shape!=fixed.gamma_shape) ||
       (locked && report.model.invariant && p.invariant_fraction!=fixed.invariant_fraction) ||
       (type==Datatype::codon && (m.at("frequency_source").string()!=
           (has_option(source,"--codon-frequencies")?"supplied":"empirical_unambiguous_half_count") ||
           p.codon_composition!=fixed.codon_composition || (locked && p.omega!=fixed.omega))))
        invalid("Inconsistent saved substitution settings");
    return substitution;
}

void verify_model(const Json& run,const AnalysisOptions& source,const ValidationReport& report) {
    const auto& model=run.at("model");
    const auto type=report.alignment.datatype;
    const bool mad=source.search.mad_rooting;
    const auto id="baseline:"+std::string(type==Datatype::dna?"DNA":type==Datatype::aa?"AA":"CODON")+
        ":"+report.model.text+":DTLX:undated:constant:X1"+(mad?":mad":"");
    if(report.dtl_mode!="undated" || report.undated_branch_model!="constant" || report.reconciliation!="DTLX" ||
       model.at("dtl_mode").string()!="undated" || model.at("reconciliation").string()!="DTLX" ||
       run.at("undated_branch_model").string()!="constant" || run.contains("species_branch_weights") ||
       model.at("discordance_model").string()!="X1") unsupported("support requires constant undated DTLX");
    if(source.msc_eta!="off" || source.conversion_search!="off" || run.contains("conversion_search") ||
       !run.at("msc_eta").null())
        unsupported("Cannot verify MSC-guided or conversion-selected fits for support");
    const auto& x=source.input.x_rate;
    if(x.starts_with("fixed:")) close_score(parse_number(x.substr(6),"eta"),model.at("eta").number(),"fixed eta",0);
    else if(source.parameter_mode=="fixed") invalid("Missing fixed eta");
    const auto& diagnostic=run.at("x1_diagnostics");
    const bool fixed=x.starts_with("fixed:");
    const bool infer=source.arguments[1]=="infer";
    const bool estimated=diagnostic.at("eta_estimated").boolean();
    if(infer && source.root_search=="fixed" && report.gene_tree.unrooted)
        invalid("Unrooted input for fixed root search");
    if(run.contains("event_inference")!=(source.event_decision.mode!="off"))
        invalid("Saved event inference disagrees with source settings");
    if(diagnostic.at("eta_policy").string()!=(fixed?"fixed":"copy_tree_ml") ||
       (fixed && estimated) || (!fixed && run.at("exit_code").number()==0 && !estimated) ||
       diagnostic.at("eta_at_upper_bound").boolean()!=(model.at("eta").number()==1))
        invalid("Saved X1 settings disagree with fitted model");
    if(run.at("scores").contains("log_mad_root_weight")!=mad ||
       run.at("scores").at("objective_kind").string()!=(mad || source.x_penalty>0?"penalized_joint_tree":"joint_tree_ml") ||
       model.at("coalescent_lengths_used").boolean() ||
       model.at("eta_penalty_formula").string()!="-lambda*eta_unnormalized" ||
       run.at("model_id").string()!=id || model.at("parameter_mode").string()!=source.parameter_mode ||
       model.at("criterion").string()!=(mad?"mad_weighted_joint_tree":source.x_penalty>0?"explicit_eta_penalty":"ml") ||
       model.at("x_penalty").number()!=source.x_penalty || model.at("species_units").string()!=report.species_units ||
       model.at("datatype").string()!=datatype_name(type) || model.at("substitution").string()!=report.model.text ||
       model.at("observation_mode").string()!=(report.quality.observation_mode=="complete-assumption"?"complete-assumption":"species-probabilities") ||
       model.at("ascertainment").string()!=source.input.ascertainment ||
       model.at("origin").at("mode").string()!=source.input.origin || !model.at("origin").at("includes_root_ancestor_branch").boolean() ||
       model.at("dtl_parameters").at("semantics").string()!="undated_dimensionless_propensities" ||
       run.at("search").at("root_search_mode").string()!=(source.arguments[1]=="infer"?source.root_search:"fixed"))
        invalid("Saved model disagrees with arguments or data");
}

}

VerifiedFit verify_fit(const SupportSource& saved,std::optional<MemoryBudget>& budget,
                       std::vector<fs::path>& paths) {
    const auto& run=saved.record;
    auto source=saved.settings;
    const auto& state=run.at("reconciliation_state");
    const auto& model=run.at("model");
    const auto& scores=run.at("scores");
    const auto& outputs=run.at("outputs");
    const bool mad=source.search.mad_rooting;
    if(mad && budget) unsupported("MAD workspace is not budgeted");
    std::optional<DtlParameters> start;
    auto report=original_data(saved,source,paths,start);
    if(budget) budget->check_peak();
    verify_model(run,source,report);
    const auto& alignment=report.alignment;
    const auto& runtime=run.at("runtime");
    if(runtime.at("sites").number()!=double(alignment.sites) ||
       runtime.at("sequences").number()!=double(alignment.masks.size()) ||
       runtime.at("species").number()!=double(report.species_tree.leaf_labels().size()))
        invalid("Original data dimensions disagree with run");
    if(budget) {
        // Admit the tree parser, simultaneous state copies, mapping strings,
        // generated Newick and JSON scratch before reconstructing the state.
        auto bytes=input_structure("gene_tree",state.at("gene_tree").string());
        for(const auto* role:{"mapping","gene_tree","species_tree"})
            bytes=support_add(bytes,support_mul(16,report.input_files.at(role).decoded_bytes));
        bytes=support_add(bytes,support_mul(2048,support_add(report.mapping.size(),report.species_tree.nodes.size())));
        bytes=support_add(bytes,support_mul(12,state.at("gene_tree").string().size()));
        budget->admit_support(support_baseline(*budget),bytes);
    }
    Tree gene=parse_newick(state.at("gene_tree").string(),false);
    if(gene.unrooted || gene.leaf_labels()!=report.gene_tree.leaf_labels() ||
       canonical_newick(gene)!=outputs.at("gene_tree_newick").string())
        invalid("Saved returned topology, lengths or tips disagree");
    for(const auto& node:gene.nodes)
        if(node.parent && !node.length) invalid("Missing fitted branch length");
    verify_completion(saved,source,report,gene);
    const auto& rates=model.at("dtl_parameters");
    const DtlParameters p{rates.at("duplication").number(),rates.at("transfer").number(),rates.at("loss").number()};
    const double eta=model.at("eta").number();
    const bool cond=source.input.ascertainment=="at-least-one";
    const auto& origin=source.input.origin;
    const auto& species=report.species_tree;
    const auto& quality=report.quality;
    const auto& mapping=report.mapping;
    // Trials and derivatives are charged even if nothing is installed.
    // A single search stage counts committed moves and verified branch
    // updates separately. Alternate starts and terminal selection can
    // replace the entire tree independently of those counters.
    const bool evaluate=source.arguments[1]=="evaluate";
    const auto& search=run.at("search");
    const bool initial_only=!evaluate && search.at("evaluations").number()==1;
    const bool original_topology=evaluate || initial_only ||
        (run.at("search_budget").at("stages").array().size()==1 && search.at("accepted_moves").number()==0 &&
         !run.at("terminal_nni").at("applied").boolean());
    std::optional<Tree> initial;
    if(original_topology) {
        std::size_t initialized=0,repaired=0;
        initial=initial_gene_tree(source,report,!evaluate,initialized,repaired);
        if(search.at("initialized_branches").number()!=double(initialized))
            invalid("Incorrect number of initialized branches");
        if(initial->unrooted) {
            RootCandidates roots(*initial);
            if(!roots.next()) invalid("No initial root");
            initial=roots.tree();
        }
        if(!initial_only && search.at("branch_updates").number()>0) {
            // A branch fit can replace edge lengths only. Match by ordered
            // traversal because parsing the returned tree renumbers nodes.
            // The state comparison below still checks every split and label.
            const auto before=postorder(*initial),after=postorder(gene);
            if(before.size()!=after.size()) invalid("Unexpected fitted tree size");
            for(std::size_t i=0;i<before.size();++i)
                if(before[i]!=initial->root) initial->nodes[before[i]].length=gene.nodes[after[i]].length;
        }
    }
    const auto reconstructed=fixed_history_state(species,initial?*initial:gene,quality,mapping,p,origin,cond,eta,
        "DTLX",scores.at("log_reconciliation").number(),report.species_units);
    if(reconstructed.dump()!=state.dump()) invalid("Saved state disagrees with inputs or fitted conditions");

    if(budget) {
        budget->check_peak();
        MemoryRequest request;
        request.limit=budget->plan().limit;
        request.sequences=mapping.size();
        request.patterns=count_sequence_patterns(report.alignment);
        request.species_nodes=species.nodes.size();
        const auto resident=support_baseline(*budget);
        request.resident=resident;
        for(const auto* role:{"mapping","gene_tree","species_tree"})
            request.resident=support_add(request.resident,support_mul(4,report.input_files.at(role).decoded_bytes));
        request.states=alignment.datatype==Datatype::dna?4:alignment.datatype==Datatype::aa?20:61;
        request.categories=static_cast<std::size_t>(report.model.categories)+report.model.invariant;
        request.root_ceiling=request.inside_ceiling=0;
        auto plan=plan_memory(request);
        plan.resident=resident; // Input copies are part of fixed workspace.
        plan.support_peak=budget->plan().support_peak;
        plan.planned_peak=std::max(plan.planned_peak,budget->plan().planned_peak);
        budget.emplace(plan);
    }

    // Branch derivatives, proposals and verification all charge the search
    // ledger. Only ParameterEstimator counts parameter trials. Its counters
    // describe the original start only while the same estimator owns the fit.
    // A later DTLX stage or alternate seed may inherit a fitted model.
    const bool single_start=evaluate || run.at("search_budget").at("stages").array().size()==1;
    bool no_parameter_trials=initial_only, no_rate_trials=initial_only;
    if(single_start && source.parameter_mode=="ml" && !saved.interrupted()) {
        const auto& diagnostics=run.at("parameter_diagnostics");
        no_parameter_trials |= diagnostics.at("trials").number()==0;
        // Testing a distinct rate vector requires building its backend at
        // least once, even when the sequence model has already changed.
        no_rate_trials |= no_parameter_trials || diagnostics.at("DTL_backend_builds").number()==0;
    }
    const auto initial_rates=start.value_or(DtlParameters{.1,.1,.2});
    if(no_rate_trials && (p.duplication!=initial_rates.duplication || p.transfer!=initial_rates.transfer ||
                          p.loss!=initial_rates.loss))
        invalid("Saved rates changed without a rate trial");
    auto substitution=verify_substitution(run,report,source,initial_rates,no_parameter_trials);
    if(start && source.parameter_mode=="ml") {
        // The supplied rates are an ML start, not necessarily the final rates.
        UndatedDtl initial(species,quality,mapping,*start,origin,cond);
    }
    {
        // One independent check on the returned fit. No search, parameter
        // updates, sequence rooting model fits or event-decision refits.
        UndatedDtl verifier(species,quality,mapping,p,origin,cond,false,false,
                            RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        {
            SequenceLikelihood sequence(report.alignment,substitution,false,false,
                                        budget?budget->plan().block_patterns:0);
            if(runtime.at("patterns").number()!=double(sequence.pattern_count()))
                invalid("Original alignment pattern count disagrees with run");
            auto verified=score_tree(gene,sequence,&verifier,eta,source.x_penalty);
            if(mad) apply_mad_root_weight(verified,gene);
            close_score(verified.reconciliation,scores.at("log_reconciliation").number(),"reconciliation likelihood");
            close_score(verified.ascertainment_correction,scores.at("log_ascertainment_correction").number(),"ascertainment");
            close_score(verified.sequence,scores.at("log_sequence").number(),"sequence likelihood",1e-7);
            close_score(verified.parameter_prior,scores.at("log_parameter_prior").number(),"eta penalty");
            if(mad) close_score(verified.log_mad_root_weight,scores.at("log_mad_root_weight").number(),"MAD");
            close_score(verified.objective,scores.at("objective_value").number(),"objective",1e-7);
        }
    }
    return {std::move(report),std::move(gene),p,eta,std::move(substitution)};
}
}
