// Differential native transcript, plus small independent dense and gradients.
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <stdexcept>

std::size_t records=0,oracles=0;
void emit(double value){std::cout<<std::bit_cast<std::uint64_t>(value)<<' ';++records;}
void score(aioi::UndatedDtl& model,const aioi::Tree& tree,double eta,aioi::UndatedDtl* oracle){
    const auto x=model.evaluate(tree,eta);emit(x.log_likelihood);emit(x.log_unconditional);emit(x.log_ascertainment_correction);
    if(oracle){const auto y=oracle->evaluate(tree,eta);++oracles;
        if(std::isfinite(x.log_likelihood)!=std::isfinite(y.log_likelihood)||
            (std::isfinite(x.log_likelihood)&&std::abs(x.log_likelihood-y.log_likelihood)>1e-9))throw std::runtime_error("Independent dense mismatch");}
}
std::string topology(unsigned a,unsigned b,const std::string& p,bool comb){if(b-a==1)return p+std::to_string(a);const auto m=comb?a+1:(a+b)/2;return "("+topology(a,m,p,comb)+","+topology(m,b,p,comb)+")";}
int main(){try{
    for(unsigned ns:{1U,4U,8U,32U,64U,128U,1000U})for(bool comb:{false,true}){
        if(comb&&ns>128)continue;const unsigned ng=ns==1?4:std::min(128U,2*ns);
        const auto sp=aioi::parse_newick(topology(0,ns,"S",comb)+";",true);
        auto tree=aioi::parse_newick(topology(0,ng,"g",comb)+";",false);
        std::map<std::string,std::string> mapping;for(unsigned i=0;i<ng;++i)mapping["g"+std::to_string(i)]="S"+std::to_string((7*i+1)%ns);
        for(double rho:{.7,1.})for(double transfer:{0.,1e-12,.04})for(auto limits:{aioi::InsideCacheLimits{0,0},aioi::InsideCacheLimits{1048576,4096}}){
            aioi::QualityResult quality;for(unsigned i=0;i<ns;++i)quality.species["S"+std::to_string(i)].detection=rho;
            aioi::InsideCacheBudget budget(limits);aioi::UndatedDtl model(sp,quality,mapping,{.02,transfer,.3});
            std::unique_ptr<aioi::UndatedDtl> oracle;
            if(ns<=8)oracle=std::make_unique<aioi::UndatedDtl>(sp,quality,mapping,aioi::DtlParameters{.02,transfer,.3},"uniform",true,false,false);
            for(double value:model.extinction())emit(value);for(double value:model.biological_extinction())emit(value);emit(model.ascertainment_probability());emit(model.extinction_residual());
            for(double eta:{0.,.37,1.,0.}){
                score(model,tree,eta,oracle.get());
                aioi::NniCandidates candidates(tree);for(unsigned i=0;i<2&&candidates.next();++i)score(model,candidates.tree(),eta,oracle.get());
            }
            auto generation=model.with_parameters({.03,transfer,.2});score(*generation,tree,.37,nullptr);
            {aioi::InsideCacheBudget zero({0,0});score(model,tree,0,oracle.get());
                if(model.cache_statistics().bytes||model.cache_statistics().entries)throw std::runtime_error("Disabled cache retained values");}
            score(model,tree,.37,oracle.get());
            if(ns<=8){const auto g=model.evaluate_gradient(tree,.37,true);emit(g.score.log_likelihood);for(double d:g.gradient)emit(d);}
            const auto c=model.cache_statistics();if(c.bytes>limits.bytes||c.entries>limits.entries)throw std::runtime_error("Cache escaped limits");
        }
    }
    std::cout<<"\nrecords="<<records<<" independent_dense="<<oracles<<'\n';
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
