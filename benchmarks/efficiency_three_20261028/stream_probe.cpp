#include "aioi/likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

std::string balanced(std::size_t a,std::size_t b) {
    if(b-a==1)return "g"+std::to_string(a)+":.03";
    const auto m=a+(b-a)/2;return "("+balanced(a,m)+","+balanced(m,b)+"):.03";
}
std::uint64_t hash=1469598103934665603ULL;std::size_t checked=0;
void append(double value) {hash^=std::bit_cast<std::uint64_t>(value);hash*=1099511628211ULL;++checked;}
void exact(double a,double b) {if(std::bit_cast<std::uint64_t>(a)!=std::bit_cast<std::uint64_t>(b)) throw std::runtime_error("Bit mismatch against unblocked reference");}
template<class Values> void values(const Values& a,const Values* b=nullptr) {
    if(b&&a.size()!=b->size()) throw std::runtime_error("Profile shape differs");
    for(std::size_t i=0;i<a.size();++i) {append(a[i]);if(b) exact(a[i],(*b)[i]);}
}
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("genes sites block profiles verify");
    const auto genes=std::stoull(argv[1]),sites=std::stoull(argv[2]),block=std::stoull(argv[3]),work=std::stoull(argv[4]);const bool verify=std::stoi(argv[5]);
    aioi::Alignment a;a.datatype=aioi::Datatype::aa;a.sites=sites;std::mt19937_64 rng(20261028);
    for(std::size_t tip=0;tip<genes;++tip) {
        auto& masks=a.masks["g"+std::to_string(tip)];
        for(std::size_t site=0;site<sites;++site) masks.push_back(site%13==12?masks[0]:site%67==0?std::uint64_t{3}:std::uint64_t{1}<<(rng()%20));
    }
    auto tree=aioi::parse_newick(balanced(0,genes)+";",false);
    const auto model=aioi::parse_model("LG+G4+I",a.datatype);auto substitution=aioi::make_substitution(model,a.datatype);
    std::unique_ptr<aioi::SequenceLikelihood> reference;
    if(verify) reference=std::make_unique<aioi::SequenceLikelihood>(a,substitution,true,true);
    aioi::MemoryPlan plan;plan.limit=std::numeric_limits<std::size_t>::max();plan.block_patterns=block;
#if AIOI_EXP_STREAM
    plan.stream_cache=16*1024*1024;
#endif
    aioi::MemoryBudget budget(plan);aioi::SequenceLikelihood sequence(a,substitution,true,true);
    aioi::TimingSession timing(true);
    const auto start=std::chrono::steady_clock::now();
    auto root=[&]() {const auto v=sequence.evaluate(tree);append(v);if(reference) exact(v,reference->evaluate(tree));};
    root();aioi::EdgeLikelihood profile,expected;
    for(std::size_t i=0;i<work;++i) {
        aioi::NodeId edge=static_cast<aioi::NodeId>(1+i%(tree.nodes.size()-1));if(edge==tree.root) edge=0;
        if(i%5==4) tree.nodes[edge].length=.011+.003*static_cast<double>(i%7);
        if(i==work/3) {aioi::NniCandidates candidates(tree);if(candidates.next()) tree=candidates.view().tree();}
        if(i==2*work/3) {
            aioi::SubstitutionParameters p;p.gamma_shape=.7;p.invariant_fraction=.17;
            substitution=aioi::make_substitution(model,a.datatype,p);sequence.set_substitution(substitution);if(reference) reference->set_substitution(substitution);
        }
        sequence.prepare_edge_likelihood(tree,edge,profile);
        if(reference) reference->prepare_edge_likelihood(tree,edge,expected);
        values(profile.coefficients,reference?&expected.coefficients:nullptr);
        values(profile.inside,reference?&expected.inside:nullptr);values(profile.outside,reference?&expected.outside:nullptr);
        values(profile.log_scales,reference?&expected.log_scales:nullptr);values(profile.pattern_weights,reference?&expected.pattern_weights:nullptr);
        for(double length:{0.,.0000000001,.02,.2}) {
            const auto v=profile.evaluate(length);append(v);if(reference) exact(v,expected.evaluate(length));
            const auto d=profile.derivatives(length);if(reference) {const auto e=expected.derivatives(length);values(d,&e);}else values(d);
        }
        if(i%4==3) root();
        if(i==work-2) {sequence.release_workspace();if(reference) reference->release_workspace();}
    }
    root();const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"hash\":\""<<hash<<"\",\"checked_values\":"<<checked<<",\"profile\":"<<timing.json()<<"}\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
