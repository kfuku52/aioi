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
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("taxa sites dna|aa balanced|ladder all-branches-change|candidate-nni");
    const auto taxa=static_cast<unsigned>(std::stoul(argv[1])),sites=static_cast<unsigned>(std::stoul(argv[2]));
    const bool aa=std::string(argv[3])=="aa",ladder=std::string(argv[4])=="ladder";
    const std::string mode=argv[5];
    if(taxa<2||taxa>10000||sites<1||sites>10000||(mode!="all-branches-change"&&mode!="candidate-nni")) throw std::runtime_error("Invalid registered fixed-work case");
    const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.2;
    parameters.frequencies={.1,.2,.3,.4};parameters.exchangeabilities={1,2,3,4,5,6};
    const auto sub=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype,parameters);
    auto tree=aioi::parse_newick(topology(0,taxa,ladder)+";",false);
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
    aioi::SequenceLikelihood likelihood(alignment,sub);
    const double initial=likelihood.evaluate(tree);
    const double independent=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(alignment),sub);
    if(std::abs(initial-independent)>1e-7) throw std::runtime_error("Independent pruning disagreement");
    // V4 keeps multi-second AA NNI samples without repeating the long V3
    // pilot's tens of seconds per process. Both paired binaries use this
    // exact driver and equal work; V3 absolute times remain separate.
    const unsigned rounds=mode=="candidate-nni"&&aa&&taxa>=32?
        std::max(2u,240u/taxa):std::max(8u,2400u/taxa);
    std::uint64_t checksum=1469598103934665603ULL,work=0;
    auto record=[&](double value) {if(!std::isfinite(value)) throw std::runtime_error("Nonfinite likelihood");checksum^=std::bit_cast<std::uint64_t>(value);checksum*=1099511628211ULL;++work;};
    auto start=std::chrono::steady_clock::now();
    for(unsigned iteration=0;iteration<rounds;++iteration) {
        if(mode=="all-branches-change") {
            for(auto id:order) if(id!=tree.root) tree.nodes[id].length=.015+.001*((iteration*13+id*7)%200);
            record(likelihood.evaluate(tree));
        } else {
            aioi::NniCandidates candidates(tree);
            while(candidates.next()) record(likelihood.evaluate(candidates.view()));
        }
    }
    const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<std::setprecision(17)<<"{\"inner_seconds\":"<<seconds<<",\"work\":"<<work<<",\"checksum\":\""<<checksum<<"\",\"patterns\":"<<likelihood.pattern_count()<<",\"backend\":\""<<likelihood.backend()<<"\",\"initial_likelihood\":"<<initial<<",\"independent_error\":"<<initial-independent<<"}\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
