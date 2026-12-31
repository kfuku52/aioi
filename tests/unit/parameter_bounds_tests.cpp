#include "aioi/parameters.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/error.hpp"
#include <cfenv>
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>

void check_warm_r4_limits() {
    using aioi::detail::warm_r4_trial_shape;
    using aioi::detail::warm_r4_trial_memory;
    constexpr auto mib=1ULL<<20, gib=1ULL<<30;
    const int saved=std::fegetround();
    if(saved<0 || std::fesetround(FE_DOWNWARD)) throw std::runtime_error("Cannot test directed rounding");
    const bool directed=aioi::detail::warm_r4_trial_environment();
    if(std::fesetround(saved) || directed) throw std::runtime_error("Warm FreeRate pairs need default rounding");
    for(unsigned states:{4u,20u}) {
        const auto low=states==4 ? 1024u : 512u, high=states==4 ? 1536u : 768u;
        if(!warm_r4_trial_shape(8,8192,states,low) || !warm_r4_trial_shape(8,10000,states,high) ||
           warm_r4_trial_shape(8,8191,states,high) || warm_r4_trial_shape(8,10001,states,high) ||
           warm_r4_trial_shape(8,10000,states,low-1) || warm_r4_trial_shape(8,8192,states,high+1) ||
           warm_r4_trial_shape(7,10000,states,high) || warm_r4_trial_shape(9,10000,states,high) ||
           warm_r4_trial_shape(16,10000,states,high) || warm_r4_trial_shape(8,10000,61,high))
            throw std::runtime_error("Warm FreeRate pair selected the wrong workload");
        const auto row=4*(states+1)*sizeof(double);
        const auto limit=256*mib/row, required=2*(128*mib+limit*row);
        if(!warm_r4_trial_memory(states,limit,required,46*gib) ||
           warm_r4_trial_memory(states,limit+1,32*gib,gib) ||
           warm_r4_trial_memory(states,limit,required-1,gib) ||
           warm_r4_trial_memory(states,1,0,gib) || warm_r4_trial_memory(states,1,gib,0) ||
           warm_r4_trial_memory(states,1,gib,46*gib+1) ||
           warm_r4_trial_memory(states,std::numeric_limits<std::size_t>::max(),32*gib,gib))
            throw std::runtime_error("Warm FreeRate replica exceeded workspace limits");
    }
}

void check_r4_budget(bool mismatches) {
    aioi::ValidationReport report;
    report.model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    report.alignment=aioi::parse_fasta(mismatches?">a\nAAAA\n>b\nCCCC\n":">a\nAAAA\n>b\nAAAA\n","dna");
    report.reconciliation="none";
    const auto tree=aioi::parse_newick("(a:.25,b:.25);",false);
    const auto patterns=aioi::compress_patterns(report.alignment);
    auto reference=[&](const aioi::SubstitutionParameters& parameters) {
        return aioi::reference_sequence_log_likelihood(tree,patterns,
            aioi::make_substitution(report.model,aioi::Datatype::dna,parameters));
    };
    aioi::SubstitutionParameters original;
    auto medium=original, narrow=original;
    medium.free_rate_rates={.85,.95,1.05,1.15};
    narrow.free_rate_rates={.985,.995,1.005,1.015};
    medium.free_rate_weights=narrow.free_rate_weights={1,1,1,1};
    const auto initial=reference(original);
    if((reference(medium)>initial)!=mismatches || (reference(narrow)>reference(medium))!=mismatches)
        throw std::runtime_error("Fixture did not distinguish R4 starts");
    for(std::size_t budget=0;budget<=2;++budget) {
        auto parameters=original;
        aioi::SequenceLikelihood sequence(report.alignment,aioi::make_substitution(report.model,aioi::Datatype::dna,parameters));
        aioi::SearchModel model{sequence};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> backend;
        aioi::ParameterEstimator estimator(report,{},"uniform",true,false,parameters,rates,backend,model);
        auto score=aioi::score_tree(tree,sequence,nullptr,0);
        std::size_t used=0;
        if(estimator.fit_sequence(tree,score,used,budget,true) || used!=budget)
            throw std::runtime_error("R4 screen exceeded the evaluation budget");
        const double best=mismatches && budget>0?reference(budget==1?medium:narrow):initial;
        if(std::abs(score.sequence-best)>1e-10 || std::abs(reference(parameters)-best)>1e-10 ||
           std::abs(sequence.evaluate(tree)-best)>1e-10)
            throw std::runtime_error("Interrupted R4 screen lost the best scored state");
    }
}

void check_free_rate_line(aioi::Datatype type) {
    const bool dna=type==aioi::Datatype::dna;
    const auto model=aioi::parse_model(dna?"GTR+R4":"LG+R4",type);
    const auto alignment=aioi::parse_fasta(">a\nAAAA\n>b\nAAAA\n",dna?"dna":"aa");
    const auto patterns=aioi::compress_patterns(alignment);
    for(unsigned budget:{0u,1u,2u,8u}) {
        aioi::SubstitutionParameters state;
        state.free_rate_rates={.1,.3,.6,1.};
        state.free_rate_weights={1.,1.,1.,1.};
        auto previous=state;
        previous.free_rate_rates.front()=.11;
        previous.free_rate_weights[1]=.99;
        if(dna) {
            previous.frequencies={.245,.25,.25,.255};
            previous.exchangeabilities[0]=1.01;
        }
        aioi::SequenceLikelihood sequence(alignment,aioi::make_substitution(model,type,state));
        aioi::SearchResult result;
        result.tree=aioi::parse_newick("(a:.25,b:.25);",false);
        result.score=aioi::score_tree(result.tree,sequence,nullptr,0);
        const std::vector<double> lengths(result.tree.nodes.size(),.5);
        unsigned accepts=0;
        const aioi::detail::FreeRateLine line{model,state};
        const auto evaluate=[&](const aioi::Tree& tree,aioi::JointScore& score) {
            if(result.evaluations==budget) return false;
            ++result.evaluations;
            score=aioi::score_tree(tree,sequence,nullptr,0);
            return true;
        };
        const auto complete=line.extend(sequence,result,previous,lengths,evaluate,[&]{++accepts;});
        // Identical tips favor shorter edges. LG reaches length zero at the
        // second point, after which further rate changes cannot improve it.
        if((budget<8 && complete) || (budget==8 && !complete) || result.evaluations>budget ||
           (budget<=2 && accepts!=budget) || (budget==8 && !dna && accepts!=2))
            throw std::runtime_error("Unexpected R4 line acceptance or budget handling");
        const auto reference=aioi::reference_sequence_log_likelihood(
            result.tree,patterns,aioi::make_substitution(model,type,state));
        // A zero-length LG tree is insensitive to the installed mixture.
        // Recheck on positive edges to expose a stale rejected trial.
        const auto probe=aioi::parse_newick("(a:.1,b:.4);",false);
        const auto probe_reference=aioi::reference_sequence_log_likelihood(
            probe,patterns,aioi::make_substitution(model,type,state));
        if(std::abs(reference-result.score.objective)>1e-9 ||
           std::abs(reference-sequence.evaluate(result.tree))>1e-9 ||
           std::abs(probe_reference-sequence.evaluate(probe))>1e-9 ||
           state.free_rate_rates.back()!=1 || state.free_rate_weights.back()!=1)
            throw std::runtime_error("R4 line left a rejected substitution installed");
    }
}

void check_free_rate_scale() {
    using namespace aioi;
    const auto model=parse_model("GTR+R4",Datatype::dna);
    const auto tree=parse_newick("(a:.1,b:.1);",false);
    // Fifteen changes favor an interior step. The endpoint loses.
    // With all sites different every contraction should lose.
    for(unsigned changes:{15u,100u}) for(unsigned budget:{0u,1u,5u}) {
        const auto data=parse_fasta(">a\n"+std::string(100,'A')+"\n>b\n"+
            std::string(100-changes,'A')+std::string(changes,'C')+"\n","dna");
        SubstitutionParameters state;
        state.free_rate_rates={.1,.3,.6,1.};
        state.free_rate_weights={1.,1.,1.,1.};
        const auto original=state;
        const auto initial=make_substitution(model,Datatype::dna,state);
        SequenceLikelihood sequence(data,initial);
        SearchResult result;
        result.tree=tree;
        result.score=score_tree(tree,sequence,nullptr,0);
        const auto before=result.score.objective;
        unsigned accepts=0;
        const detail::FreeRateLine line{model,state};
        const bool complete=line.scale(sequence,result,[&](const Tree& trial,JointScore& score) {
            if(result.evaluations==budget) return false;
            ++result.evaluations;
            const auto child=trial.nodes[trial.root].children.front();
            const auto m=sequence.edge_likelihood(trial,child).substitution;
            const double b=trial.nodes[child].length.value();
            for(unsigned i=0;i<3;++i) if(std::abs(b*m.rates[i]-.1*initial.rates[i])>1e-14)
                throw std::runtime_error("Changed slow effective length");
            const double step=std::ldexp(1.,1-static_cast<int>(result.evaluations));
            if(std::abs(m.rates[3]/m.rates[0]-(1-.25*step)/.1)>1e-13 ||
               std::abs(m.weights[3]/m.weights[0]-(1-step+step*std::exp(-8.)))>1e-14)
                throw std::runtime_error("Unexpected fast class distance or weight");
            score=score_tree(trial,sequence,nullptr,0);
            return true;
        },[&]{++accepts;});
        const bool improved=budget==5 && changes==15;
        if(!improved && (state.free_rate_rates!=original.free_rate_rates ||
           state.free_rate_weights!=original.free_rate_weights || canonical_newick(tree)!=canonical_newick(result.tree)))
            throw std::runtime_error("Rejected scale step changed the incumbent");
        const auto reference=reference_sequence_log_likelihood(result.tree,compress_patterns(data),
            make_substitution(model,Datatype::dna,state));
        if(complete!=(budget==5) || result.evaluations!=(improved?2:budget) ||
           accepts!=unsigned(improved) || result.branch_updates!=(improved?2u:0u) ||
           (improved?result.score.objective<=before:result.score.objective!=before) ||
           std::abs(reference-result.score.objective)>1e-9 ||
           std::abs(reference-sequence.evaluate(result.tree))>1e-9 ||
           state.free_rate_weights.back()!=1 || state.free_rate_rates.back()!=1)
            throw std::runtime_error("R4 scale budget, acceptance or rollback mismatch");
    }
}

void check_lg_scale() {
    using namespace aioi;
    const auto model=parse_model("LG+R4",Datatype::aa);
    const auto data=parse_fasta(">a\nAAAA\n>b\nAAAA\n","aa");
    // The fastest class can move away from the anchor during ML.
    for(double fast:{1.,2.}) {
        SubstitutionParameters state;
        state.free_rate_rates={fast,.1,.3,1.};
        state.free_rate_weights={1.,1.,1.,1.};
        SequenceLikelihood sequence(data,make_substitution(model,Datatype::aa,state));
        SearchResult result;
        result.tree=parse_newick("(a:0,b:.2);",false);
        result.score=score_tree(result.tree,sequence,nullptr,0);
        unsigned accepts=0;
        const detail::FreeRateLine line{model,state};
        const bool complete=line.scale(sequence,result,[&](const Tree& trial,JointScore& score) {
            ++result.evaluations;
            score=score_tree(trial,sequence,nullptr,0);
            return true;
        },[&]{++accepts;});
        const bool tied=fast==1.;
        const auto zero_edge=result.tree.nodes[result.tree.root].children.front();
        const auto reference=reference_sequence_log_likelihood(result.tree,compress_patterns(data),
            make_substitution(model,Datatype::aa,state));
        if(!complete || result.evaluations!=unsigned(!tied) || accepts!=result.evaluations ||
           result.branch_updates!=accepts || result.tree.nodes[zero_edge].length!=0 ||
           state.free_rate_rates[0]!=(tied?1.:4./3.) ||
           std::abs(state.free_rate_weights[0]-(tied?1.:std::exp(-8.)))>1e-14 ||
           std::abs(reference-result.score.objective)>1e-9)
            throw std::runtime_error("LG scale tie, zero edge or nonanchor mismatch");
    }
}

int main() {try {
    check_warm_r4_limits();
    check_free_rate_scale();
    check_lg_scale();
    check_free_rate_line(aioi::Datatype::dna);
    check_free_rate_line(aioi::Datatype::aa);
    check_r4_budget(false);
    check_r4_budget(true);
    aioi::ValidationReport report;
    report.model=aioi::parse_model("HKY",aioi::Datatype::dna);
    report.reconciliation="none";
    report.alignment=aioi::parse_fasta(">a\nAAAAAAAAAACCCCCCCCCC\n>b\nGGGGGGGGGGTTTTTTTTTT\n","dna");
    auto tree=aioi::parse_newick("(a:.01,b:.01);",false);
    aioi::SubstitutionParameters parameters;parameters.kappa=1;
    aioi::SequenceLikelihood sequence(report.alignment,aioi::make_substitution(report.model,aioi::Datatype::dna,parameters));
    std::unique_ptr<aioi::ReconciliationBackend> backend;
    aioi::DtlParameters rates;
    aioi::SearchModel model{sequence};
    auto score=aioi::score_tree(tree,sequence,nullptr,0);std::size_t used=1;
    aioi::ParameterEstimator estimator(report,{},"uniform",true,false,parameters,rates,backend,model);
    if(!estimator.fit_sequence(tree,score,used,10000)) throw std::runtime_error("Boundary fixture exhausted its budget");
    if(parameters.kappa!=100) throw std::runtime_error("Transition-only fixture failed to fit exact kappa upper bound");
    // The fitted state must be valid input to the next optimization basin.
    aioi::ParameterEstimator reconstructed(report,{},"uniform",true,false,parameters,rates,backend,model);
    const auto independent=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(report.alignment),
        aioi::make_substitution(report.model,aioi::Datatype::dna,parameters));
    if(std::abs(score.sequence-independent)>1e-8) throw std::runtime_error("Bounded parameter score differs from independent pruning");
    // A strict likelihood gain below the convergence threshold must still
    // retain the best evaluated boundary state, rather than the near-bound seed.
    parameters=aioi::SubstitutionParameters{};parameters.kappa=99.999999;
    sequence.set_substitution(aioi::make_substitution(report.model,aioi::Datatype::dna,parameters));
    score=aioi::score_tree(tree,sequence,nullptr,0);used=1;
    auto endpoint=parameters;endpoint.kappa=100;
    const auto endpoint_score=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(report.alignment),
        aioi::make_substitution(report.model,aioi::Datatype::dna,endpoint));
    const double small_gain=endpoint_score-score.sequence;
    if(!(small_gain>0&&small_gain<1e-8)) throw std::runtime_error("Near-bound fixture must have a strict sub-threshold improvement");
    aioi::ParameterEstimator near_bound(report,{},"uniform",true,false,parameters,rates,backend,model);
    if(!near_bound.fit_sequence(tree,score,used,10000)) throw std::runtime_error("Near-bound fixture exhausted its budget");
    if(parameters.kappa!=100) throw std::runtime_error("Strict sub-threshold gain discarded the exact kappa upper bound");
    if(std::abs(score.sequence-endpoint_score)>1e-10) throw std::runtime_error("Near-bound fitted score differs from independent endpoint pruning");
    // Clipping belongs to the internal producer, not external input validation.
    parameters.kappa=100.0000001;bool rejected=false;
    try {aioi::ParameterEstimator invalid(report,{},"uniform",true,false,parameters,rates,backend,model);}
    catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::input;}
    if(!rejected) throw std::runtime_error("Out-of-range user kappa was accepted");
    report.model=aioi::parse_model("GTR",aioi::Datatype::dna);parameters.kappa=1;
    for(double bad:{0.00009999,10000.0000001}) {
        parameters.exchangeabilities={bad,1,1,1,1,1};rejected=false;
        try {aioi::ParameterEstimator invalid(report,{},"uniform",true,false,parameters,rates,backend,model);}
        catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::input;}
        if(!rejected) throw std::runtime_error("Out-of-range user exchangeability was accepted");
    }
    std::cout<<"HKY boundary fit/reconstruction/sub-threshold best state/independent pruning and strict external bounds verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
