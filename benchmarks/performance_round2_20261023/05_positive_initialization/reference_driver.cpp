#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/parameters.hpp"
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
namespace {
using namespace aioi;
std::size_t rows=0;
void emit(double x) {std::cout<<' '<<std::hex<<std::bit_cast<std::uint64_t>(x)<<std::dec;}
void score(const ReconciliationScore& s) {emit(s.log_unconditional);emit(s.log_ascertainment_correction);emit(s.log_likelihood);std::cout<<' '<<s.bilinear_operations;}
void joint(const JointScore& s) {emit(s.sequence);emit(s.reconciliation);emit(s.ascertainment_correction);emit(s.parameter_prior);emit(s.objective);}
std::string species(unsigned a,unsigned b,bool comb) {if(b-a==1)return "S"+std::to_string(a);const auto m=comb?a+1:(a+b)/2;return "("+species(a,m,comb)+","+species(m,b,comb)+")";}
void models() {
    const auto base_gene=parse_newick("(((a:.1,b:.1):.1,c:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);",false);
    const auto roots=root_candidates(base_gene),nni=nni_neighbors(base_gene);
    for(unsigned tips:{4u,16u,50u})for(bool comb:{false,true})for(bool descendants:{false,true})for(const auto* origin:{"uniform","crown"})for(bool ascertainment:{false,true})for(double rho:{1e-6,.8})for(auto rates:{DtlParameters{.02,0,.3},DtlParameters{.08,.04,.3}})for(double eta:{0.,.3,1.}) {
        auto sp=parse_newick(species(0,tips,comb)+";",true);QualityResult q;for(auto label:sp.leaf_labels())q.species[label].detection=rho;
        std::map<std::string,std::string> mapping;unsigned i=0;for(auto gene:{"a","b","c","d","e","f"})mapping[gene]="S"+std::to_string((7*i++)%tips);
        UndatedDtl model(sp,q,mapping,rates,origin,ascertainment,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched,OptimizedRecipients::positive_exceptions,OptimizedSolve::tree_elimination,{},descendants);
        std::cout<<"model "<<rows++<<' '<<tips<<' '<<comb<<' '<<descendants<<' '<<origin<<' '<<ascertainment;emit(rho);emit(eta);emit(rates.duplication);emit(rates.transfer);emit(rates.loss);emit(model.ascertainment_probability());emit(model.extinction_residual());emit(model.finite_process_bound());
        for(auto value:model.extinction())emit(value);for(auto value:model.biological_extinction())emit(value);std::cout<<'\n';
        for(const auto* gene:{&base_gene,&roots[tips%roots.size()],&nni[tips%nni.size()]}) {
            const auto a=model.evaluate(*gene,eta);const auto gradient=model.evaluate_gradient(*gene,eta,true);
            std::cout<<"evaluation "<<rows++;score(a);score(gradient.score);for(double derivative:gradient.gradient)emit(derivative);
            score(model.evaluate(*gene,eta));std::cout<<'\n';
            if(!std::isfinite(a.log_likelihood)||!std::isfinite(gradient.score.log_likelihood))throw std::runtime_error("Nonfinite public reference score");
        }
        auto clone=model.with_parameters({.03,.015,.25});std::cout<<"clone "<<rows++;score(clone->evaluate(base_gene,eta));const auto g=clone->evaluate_gradient(base_gene,eta,true);score(g.score);for(double derivative:g.gradient)emit(derivative);std::cout<<'\n';
    }
}
void ml() {
    ValidationReport report;report.species_tree=parse_newick("((S0,S1),(S2,S3));",true);report.model=parse_model("JC",Datatype::dna);report.reconciliation="DTLX";
    report.alignment=parse_fasta(">a\nACGTACGT\n>b\nTCGTACGT\n>c\nGGGTATGT\n>d\nACGTATGC\n>e\nTCGTTCGC\n>f\nGGGTTCGC\n","dna");
    for(auto label:report.species_tree.leaf_labels())report.quality.species[label].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","S0"},{"b","S1"},{"c","S2"},{"d","S3"},{"e","S0"},{"f","S1"}};
    const auto gene=parse_newick("(((a:.1,c:.1):.1,b:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);",false);
    for(bool analytic:{false,true})for(std::size_t budget:{20u,100u}) {
        SubstitutionParameters substitution;DtlParameters rates{.1,.04,.2};SequenceLikelihood sequence(report.alignment,make_substitution(report.model,Datatype::dna));
        auto backend=std::make_unique<UndatedDtl>(report.species_tree,report.quality,mapping,rates,"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        SearchModel model{sequence,backend.get(),.3,{}};auto current=score_tree(gene,sequence,backend.get(),model.eta);const auto initial=current.objective;std::size_t used=1;
        ParameterEstimator estimator(report,mapping,"uniform",true,true,substitution,rates,backend,model,true,analytic);
        const bool changed=estimator.fit(gene,current,used,budget);
        if(used>budget||current.objective<initial-1e-8)throw std::runtime_error("Public ML violates budget or monotonicity");
        std::cout<<"ml "<<rows++<<' '<<analytic<<' '<<budget<<' '<<used<<' '<<changed;emit(initial);joint(current);emit(rates.duplication);emit(rates.transfer);emit(rates.loss);emit(model.eta);std::cout<<'\n';
        const auto verified=score_tree(gene,sequence,backend.get(),model.eta);std::cout<<"ml_verified "<<rows++;joint(verified);std::cout<<'\n';
    }
}
}
int main(){try{models();ml();std::cout<<"complete rows="<<rows<<'\n';}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}
