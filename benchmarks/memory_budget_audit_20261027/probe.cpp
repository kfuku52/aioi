#include "aioi/likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <iostream>
#include <iomanip>
#include <limits>
#include <random>
std::string balanced(std::size_t a,std::size_t b) {
    if(b-a==1)return "g"+std::to_string(a)+":.1";
    const auto m=a+(b-a)/2;return "("+balanced(a,m)+","+balanced(m,b)+"):.1";
}
int main(int argc,char**) {try {
    if(argc>1) {
        aioi::MemoryRequest r;r.limit=std::numeric_limits<std::size_t>::max();
        r.sequences=r.patterns=r.states=r.categories=r.species_nodes=1;
        r.root_diagnostics=true;r.root_ceiling=r.limit;r.inside_ceiling=0;
        const auto p=aioi::plan_memory(r);
        if(p.planned_peak>r.limit)return 2;
        std::cout<<"large allocation stays within its budget\n";return 0;
    }
    aioi::Alignment a;a.datatype=aioi::Datatype::aa;a.sites=512;
    std::mt19937_64 rng(20261027);
    for(std::size_t i=0;i<64;++i) for(std::size_t site=0;site<a.sites;++site)
        a.masks["g"+std::to_string(i)].push_back(std::uint64_t{1}<<(rng()%20));
    const auto tree=aioi::parse_newick(balanced(0,64)+";",false);
    auto s=aioi::make_substitution(aioi::parse_model("LG+G4+I",a.datatype),a.datatype);
    aioi::TimingSession timing(true);aioi::SequenceLikelihood stream(a,s,true,false,128);
    std::cout<<std::hexfloat<<stream.evaluate(tree)<<'\n';
    aioi::EdgeLikelihood profile;
    for(aioi::NodeId edge=0,work=0;work<32;++edge) {
        if(edge==tree.root)continue;
        ++work;
        stream.prepare_edge_likelihood(tree,edge,profile);
        for(double value:profile.derivatives(.2))std::cout<<std::hexfloat<<value<<' ';
        std::cout<<'\n';
    }
    std::cerr<<timing.json()<<'\n';
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 5;}}
