// Exercise the new schedules at the public library boundary. Compile against
// each threaded prototype; the stdout digest must also agree across binaries.
#include "aioi/detail/dense_lu.hpp"
#include "aioi/detail/study_threads.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>

namespace {
void record(std::string& bytes,double x) {
    if(!std::isfinite(x)) throw std::runtime_error("Non-finite oracle score");
    bytes.append(reinterpret_cast<const char*>(&x),sizeof(x));
}
std::string subtree(const std::string& prefix,unsigned begin,unsigned end) {
    if(end-begin==1) return prefix+std::to_string(begin);
    const auto mid=begin+(end-begin)/2;
    return "("+subtree(prefix,begin,mid)+","+subtree(prefix,mid,end)+")";
}
void matrices(std::string& bytes) {
    std::mt19937 rng(1811);
    for(unsigned n:{255u,256u,257u}) {
        std::vector<double> a(n*n);
        for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j)
            a[i*n+j]=i==j?2.:static_cast<double>(int(rng()%21)-10)/(40*n);
        for(unsigned j=0;j<n;++j) std::swap(a[j],a[(n-1)*n+j]);
        aioi::detail::DenseLu lu(a,true);
        for(unsigned width:{0u,1u,7u,8u,9u,15u,16u,17u,19u,31u,32u,33u,65u}) {
            std::vector<std::vector<double>> rhs(width,std::vector<double>(n));
            for(unsigned i=0;i<width;++i) for(double& x:rhs[i])
                x=static_cast<double>(int(rng()%19)-9)*(i%3==0?0.:i%3==1?1e-180:1e80);
            for(const auto& column:lu.solve_many(rhs)) for(double x:column) record(bytes,x);
        }
    }
}
void reconciliation(std::string& bytes) {
    const auto species=aioi::parse_newick(subtree("s",0,129)+";",true);
    const auto gene=aioi::parse_newick(subtree("g",0,75)+";",false);
    std::map<std::string,std::string> mapping;
    aioi::QualityResult q;
    for(auto label:species.leaf_labels()) q.species[label].detection=.9;
    for(unsigned i=0;i<75;++i) mapping["g"+std::to_string(i)]="s"+std::to_string((13*i)%129);
    aioi::UndatedDtl engine(species,q,mapping,{.07,.03,.21},"uniform",true,false,false,
        aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
    for(double eta:{0.,.3,1.,0.}) {
        auto s=engine.evaluate(gene,eta);
        record(bytes,s.log_unconditional);record(bytes,s.log_likelihood);
        record(bytes,s.log_ascertainment_correction);record(bytes,static_cast<double>(s.bilinear_operations));
    }
}
void pruning(std::string& bytes,const std::string& dt) {
    std::mt19937 rng(483);
    const std::string alphabet=dt=="aa"?"ARNDCQEGHILKMFPSTWYVBZX?-":"ACGTN-R";
    std::string fasta;
    for(unsigned tip=0;tip<1000;++tip) {
        fasta+=">t"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<129;++site) fasta+=alphabet[rng()%alphabet.size()];
        fasta+='\n';
    }
    const auto alignment=aioi::parse_fasta(fasta,dt);
    auto tree=aioi::parse_newick(subtree("t",0,1000)+";",false);
    std::vector<aioi::NodeId> tips;
    for(auto id:aioi::postorder(tree)) {
        if(id!=tree.root) tree.nodes[id].length=.03+.002*(id%47);
        if(tree.nodes[id].leaf()) tips.push_back(id);
    }
    const auto model=aioi::parse_model(dt=="aa"?"LG+R4":"GTR+R4",alignment.datatype);
    aioi::SubstitutionParameters p;
    p.free_rate_weights={1.,2.,3.,4.};p.free_rate_rates={.04,.45,1.,2.2};
    auto sub=aioi::make_substitution(model,alignment.datatype,p);
    aioi::SequenceLikelihood engine(alignment,sub,true,true);
    for(unsigned step=0;step<5;++step) {
        if(step==1) {
            std::swap(tree.nodes[tips[0]].label,tree.nodes[tips[800]].label);
            p.free_rate_rates[0]=0.;sub=aioi::make_substitution(model,alignment.datatype,p);engine.set_substitution(sub);
        }
        if(step==2) tree.nodes[tips[17]].length=.31;
        if(step==3) {
            std::swap(tree.nodes[tips[0]].label,tree.nodes[tips[800]].label);
            p.free_rate_rates[2]=1.7;sub=aioi::make_substitution(model,alignment.datatype,p);engine.set_substitution(sub);
        }
        if(step==4) engine.release_workspace();
        const double score=engine.evaluate(tree);
        aioi::SequenceLikelihood fresh(alignment,sub,false);
        if(!(std::abs(score-fresh.evaluate(tree))<=1e-7)) throw std::runtime_error("Independent BEAGLE check failed");
        if(step==0) {
            // Equal-width blocks replace tip masks in-place. The numerical
            // row certificate must expire even when the taxon is unchanged.
            aioi::SequenceLikelihood blocked(alignment,sub,true,true,32);
            const auto blocked_score=blocked.evaluate(tree);
            if(blocked_score!=score || blocked.evaluate(tree)!=score)
                throw std::runtime_error("Explicit site-block rescore differs");
            record(bytes,blocked_score);
        }
        record(bytes,score);
        auto profile=engine.edge_likelihood(tree,tips[17]);
        for(double x:profile.coefficients) record(bytes,x);
        record(bytes,profile.evaluate(*tree.nodes[tips[17]].length));
    }
}
}
int main() {
    try {
        std::string baseline;
        for(unsigned workers:{1u,4u}) {
            aioi::detail::study_threads=workers;
            std::string bytes;
            matrices(bytes);reconciliation(bytes);pruning(bytes,"dna");pruning(bytes,"aa");
            if(workers==1) baseline=bytes;
            else if(bytes!=baseline) throw std::runtime_error("Serial and parallel outputs differ");
        }
        std::cout<<aioi::sha256(baseline)<<" "<<baseline.size()<<"\n";
    } catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}
}
