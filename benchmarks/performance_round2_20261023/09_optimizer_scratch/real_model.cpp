#include "aioi/parameters.hpp"
#include <bit>
#include <cstdint>
#include <iostream>
#include <stdexcept>

static void emit(double x) {std::cout<<std::hex<<std::bit_cast<std::uint64_t>(x)<<std::dec<<' ';}
static void state(const aioi::SubstitutionParameters& sub,const aioi::DtlParameters& rates,const aioi::SearchModel& model,const aioi::JointScore& score,std::size_t used,bool complete) {
    std::cout<<used<<' '<<complete<<' ';for(double f:sub.frequencies) emit(f);for(double f:sub.exchangeabilities) emit(f);
    for(double f:{sub.kappa,sub.gamma_shape,sub.invariant_fraction,rates.duplication,rates.transfer,rates.loss,model.eta,score.sequence,score.reconciliation,score.ascertainment_correction,score.parameter_prior,score.objective}) emit(f);std::cout<<'\n';
}
int main() {try {
    aioi::ValidationReport report;report.species_tree=aioi::parse_newick("((A,B),(C,D));",true);report.model=aioi::parse_model("GTR",aioi::Datatype::dna);report.reconciliation="DTLX";
    report.alignment=aioi::parse_fasta(">a\nACGTACGTACGT\n>b\nTCGTACGTTCGT\n>c\nGGGTATGTCCGT\n>d\nACGTATGCACGT\n>e\nTCGTTCGCTCGT\n>f\nGGGTTCGCGGGT\n","dna");
    for(const auto& label:report.species_tree.leaf_labels()) report.quality.species[label].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"}};
    const auto start=aioi::parse_newick("(((a:.1,c:.1):.1,b:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);",false);
    std::size_t cases=0;
    for(bool sequence_only:{false,true}) for(bool analytic_rates:{false,true}) for(std::size_t cap:{1,7,80,250,800}) {
        aioi::SubstitutionParameters sub;aioi::DtlParameters rates{.1,.04,.2};
        aioi::SequenceLikelihood sequence(report.alignment,aioi::make_substitution(report.model,aioi::Datatype::dna,sub));
        std::unique_ptr<aioi::ReconciliationBackend> backend=std::make_unique<aioi::UndatedDtl>(report.species_tree,report.quality,mapping,rates,"uniform");
        aioi::SearchModel model{sequence,backend.get(),.3,{}};model.eta_penalty=4;model.eta_precision=16;model.eta_center=.25;model.eta_hint=.9;
        auto score=aioi::score_tree(start,sequence,backend.get(),model.eta,model.eta_penalty,model.eta_precision,model.eta_center);std::size_t used=1;
        aioi::ParameterEstimator estimator(report,mapping,"uniform",true,true,sub,rates,backend,model,true,analytic_rates);
        const bool complete=sequence_only?estimator.fit_sequence(start,score,used,cap):estimator.fit(start,score,used,cap);
        if(used>cap) throw std::runtime_error("fit escaped evaluation cap");
        std::cout<<"case "<<cases++<<' '<<sequence_only<<' '<<analytic_rates<<' '<<cap<<'\n';state(sub,rates,model,score,used,complete);std::cout<<estimator.diagnostics(start)<<'\n';
        // The same estimator and model must be reusable after an interrupted
        // fit and a real topology/root edit, with no retained scratch state.
        auto moved=aioi::root_candidates(start).back();
        auto next_score=aioi::score_tree(moved,sequence,backend.get(),model.eta,model.eta_penalty,model.eta_precision,model.eta_center);used=1;
        const bool next_complete=sequence_only?estimator.fit_sequence(moved,next_score,used,80):estimator.fit(moved,next_score,used,80);
        if(used>80) throw std::runtime_error("edited fit escaped evaluation cap");
        state(sub,rates,model,next_score,used,next_complete);std::cout<<estimator.diagnostics(moved)<<'\n';
    }
    std::cout<<"completed_fixtures "<<cases<<" model_fits "<<2*cases<<'\n';
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
