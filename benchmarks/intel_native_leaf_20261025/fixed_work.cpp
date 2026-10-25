#include "aioi/search.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <random>
#include <stdexcept>

std::string topology(unsigned first,unsigned last,bool ladder) {
    if(last-first==1) return "g"+std::to_string(first)+":0.05";
    const auto middle=ladder?last-1:first+(last-first)/2;
    return "("+topology(first,middle,ladder)+","+topology(middle,last,ladder)+"):0.05";
}
// The production M0 parser deliberately limits textual nesting to512.
// Construct only this deep synthetic fixture through the public Tree type.
aioi::Tree deep_ladder(unsigned taxa) {
    aioi::Tree tree;
    auto leaf=[&](unsigned i) {const auto id=tree.nodes.size();tree.nodes.emplace_back();tree.nodes.back().label="g"+std::to_string(i);tree.nodes.back().length=.05;return id;};
    auto root=leaf(0);
    for(unsigned i=1;i<taxa;++i) {
        const auto tip=leaf(i),parent=tree.nodes.size();tree.nodes.emplace_back();
        tree.nodes[parent].children={root,tip};tree.nodes[parent].length=.05;
        tree.nodes[root].parent=parent;tree.nodes[tip].parent=parent;root=parent;
    }
    tree.root=root;tree.nodes[root].parent.reset();return tree;
}
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("taxa sites dna|aa balanced|ladder clear|mixed");
    const auto taxa=static_cast<unsigned>(std::stoul(argv[1])),sites=static_cast<unsigned>(std::stoul(argv[2]));
    const bool aa=std::string(argv[3])=="aa",ladder=std::string(argv[4])=="ladder";
    const std::string mode=argv[5];
    if(taxa<2||taxa>10000||sites<1||sites>10000||(mode!="clear"&&mode!="mixed")) throw std::runtime_error("Invalid registered fixed-work case");
    const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.2;
    parameters.frequencies={.1,.2,.3,.4};parameters.exchangeabilities={1,2,3,4,5,6};
    const auto sub=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype,parameters);
    auto tree=ladder&&taxa>512?deep_ladder(taxa):aioi::parse_newick(topology(0,taxa,ladder)+";",false);
    aioi::Alignment alignment;alignment.datatype=datatype;alignment.columns=alignment.sites=sites;
    for(unsigned tip=0;tip<taxa;++tip) alignment.masks["g"+std::to_string(tip)].resize(sites);
    // Registered synthetic performance fixture, generated once per process
    // with identical C++ library/compiler in each matched executable.
    std::mt19937_64 rng(2026102501ULL+taxa*17ULL+sites);
    std::discrete_distribution<unsigned> category(sub.weights.begin(),sub.weights.end()),root(sub.frequencies.begin(),sub.frequencies.end());
    auto order=aioi::postorder(tree);std::reverse(order.begin(),order.end());
    std::vector<std::vector<double>> transitions;for(double rate:sub.rates) transitions.push_back(sub.transition(.05*rate));
    std::vector<unsigned> states(tree.nodes.size());
    for(unsigned site=0;site<sites;++site) {
        const auto cat=category(rng);states[tree.root]=root(rng);
        for(auto id:order) {
            const auto& node=tree.nodes[id];
            if(id!=tree.root) {const auto first=transitions[cat].begin()+states[*node.parent]*sub.states;std::discrete_distribution<unsigned> next(first,first+sub.states);states[id]=next(rng);}
            if(node.leaf()) alignment.masks[node.label][site]=std::uint64_t{1}<<states[id];
        }
    }
    if(mode=="mixed") for(auto& [label,masks]:alignment.masks) {
        (void)label;for(unsigned site=0;site<sites;++site) {
            if(site%11==0) masks[site]=(std::uint64_t{1}<<sub.states)-1;
            else if(site%7==0) masks[site]|=std::uint64_t{1}<<((std::countr_zero(masks[site])+1)%sub.states);
        }
    }
    aioi::SequenceLikelihood likelihood(alignment,sub,true,taxa>=1000);
    const double initial=likelihood.evaluate(tree);
    const double independent=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(alignment),sub);
    if(std::abs(initial-independent)>1e-7) throw std::runtime_error("Independent pruning disagreement");
    auto edges=aioi::postorder(tree);edges.erase(std::remove(edges.begin(),edges.end(),tree.root),edges.end());
    aioi::EdgeLikelihood profile;
    for(auto edge:edges) likelihood.prepare_edge_likelihood(tree,edge,profile);
    std::uint64_t checksum=1469598103934665603ULL,work=0;
    auto record=[&](double value) {checksum^=std::bit_cast<std::uint64_t>(value);checksum*=1099511628211ULL;};
    const unsigned rounds=std::max(1u,120u/taxa);double seconds=0;
    for(unsigned iteration=0;iteration<rounds;++iteration) {
        for(auto id:edges) tree.nodes[id].length=.015+.001*((iteration*13+id*7)%200);
        for(unsigned pass=0;pass<3;++pass) for(auto edge:edges) {
            const auto start=std::chrono::steady_clock::now();
            likelihood.prepare_edge_likelihood(tree,edge,profile);
            seconds+=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
            for(const auto* values:{&profile.coefficients,&profile.log_scales,&profile.inside,&profile.outside}) for(double value:*values) record(value);
            record(profile.evaluate(.12));for(double value:profile.derivatives(.12)) record(value);++work;
        }
    }
    std::cout<<std::setprecision(17)<<"{\"inner_seconds\":"<<seconds<<",\"work\":"<<work<<",\"checksum\":\""<<checksum<<"\",\"patterns\":"<<likelihood.pattern_count()<<",\"backend\":\""<<likelihood.backend()<<"\",\"initial_likelihood\":"<<initial<<",\"independent_error\":"<<initial-independent<<"}\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
