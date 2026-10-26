#include "aioi/parameters.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

int main() {try {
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
