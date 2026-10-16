// Conditional parameter-fit workload; never reports full inference convergence.
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include <iostream>
#include <iomanip>
using namespace aioi;
int main(int argc,char** argv) {try {
    if(argc!=9) unsupported("species mapping alignment gene analytic:on|off cap eta quality:none|file");
    ValidationOptions o;o.species_tree=argv[1];o.mapping=argv[2];o.alignment=argv[3];o.gene_tree=argv[4];o.datatype="dna";o.model="JC";
    if(std::string(argv[8])!="none") o.species_quality=argv[8];
    auto report=validate_inputs(o);auto mapping=parse_mapping(read_text(o.mapping));auto tree=report.gene_tree;
    if(tree.unrooted) tree=root_candidates(tree).front();
    const auto cap=static_cast<std::size_t>(parse_number(argv[6],"fit cap"));const double eta=parse_number(argv[7],"eta");
    if(std::string(argv[5])!="on"&&std::string(argv[5])!="off") invalid("analytic must be on or off");
    const bool analytic=std::string(argv[5])=="on";TimingSession timing(true);TimingScope run(TimingPhase::run);
    SubstitutionParameters sp;DtlParameters p{.02,.01,.3};SequenceLikelihood seq(report.alignment,make_substitution(report.model,Datatype::dna,sp));
    auto dtl=std::make_unique<UndatedDtl>(report.species_tree,report.quality,mapping,p);SearchModel model{seq,dtl.get(),eta,{}};
    auto score=score_tree(tree,seq,dtl.get(),eta);const auto initial=score.objective;std::size_t used=1;
    ParameterEstimator fit(report,mapping,"uniform",true,true,sp,p,dtl,model,true,analytic);bool complete=false;
    for(unsigned pass=0;pass<8;++pass) {const auto before=score.objective;if(!fit.fit(tree,score,used,cap)) break;
        if(score.objective-before<=1e-7) {complete=true;break;}}
    UndatedDtl verifier(report.species_tree,report.quality,mapping,p,"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
    const auto r=verifier.evaluate(tree,model.eta);const auto error=std::abs(r.log_likelihood-score.reconciliation);
    if(error>1e-7||score.objective<initial-1e-8) throw Error(ExitCode::numerical,"parameter gradient fit verification failed");
    run.finish();std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_tree_parameter_fit_not_full_inference\",\"analytic\":"<<(analytic?"true":"false")<<",\"complete\":"<<(complete?"true":"false")
        <<",\"evaluations\":"<<used<<",\"cap\":"<<cap<<",\"initial_objective\":"<<initial<<",\"objective\":"<<score.objective<<",\"eta\":"<<model.eta
        <<",\"rates\":["<<p.duplication<<','<<p.transfer<<','<<p.loss<<"],\"final_reference_error\":"<<error<<",\"profile\":"<<timing.json()<<"}\n";return complete?0:6;
}catch(const Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
