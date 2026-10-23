#include "aioi/likelihood.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
std::string subtree(unsigned first,unsigned last) {
    if(last-first==1) return "t"+std::to_string(first)+":0.17";
    const auto middle=(first+last)/2;
    return "("+subtree(first,middle)+","+subtree(middle,last)+"):0.13";
}
void near(double actual,double expected) {
    if(!std::isfinite(actual)||!std::isfinite(expected)||std::abs(actual-expected)>1e-8)
        throw std::runtime_error("Shared root disagrees with independent pruning");
}
void run() {
    unsigned checks=0;
    for(unsigned tips:{999u,1000u}) for(bool aa:{false,true}) {
        auto tree=aioi::parse_newick(subtree(0,tips)+";",false);
        const auto original=tree;
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";
        std::string text;
        for(unsigned tip=0;tip<tips;++tip) {
            text+=">t"+std::to_string(tip)+"\n";
            for(unsigned site=0;site<8;++site)
                text+=site==0?'A':site==1?(aa?'X':'N'):alphabet[(site+tip*(site%3))%alphabet.size()];
            text+='\n';
        }
        const auto alignment=aioi::parse_fasta(text,aa?"aa":"dna");
        const auto patterns=aioi::compress_patterns(alignment);
        const auto model=aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype);
        aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
        auto substitution=aioi::make_substitution(model,datatype,parameters);
        aioi::SequenceLikelihood likelihood(alignment,substitution,true,true);
        aioi::SequenceLikelihood legacy(alignment,substitution);
        if(legacy.backend()=="aioi-native-double-shared")
            throw std::runtime_error("Original constructor must preserve the BEAGLE path");
        if((likelihood.backend()=="aioi-native-double-shared")!=(tips>=1000))
            throw std::runtime_error("Shared-root threshold must be exact at999/1000 taxa");
        for(unsigned phase=0;phase<3;++phase) {
            if(phase==1) {
                const auto ids=aioi::postorder(tree);
                tree.nodes[ids[0]].length=0;
                tree.nodes[ids[13]].length=.61;
                parameters.gamma_shape=1.23;parameters.invariant_fraction=.9;
                substitution=aioi::make_substitution(model,datatype,parameters);
                likelihood.set_substitution(substitution);
            }
            if(phase==2) {tree=original;likelihood.release_workspace();}
            const auto expected=aioi::reference_sequence_log_likelihood(tree,patterns,substitution);
            aioi::SequenceLikelihood independent(alignment,substitution,false);
            if(independent.backend()=="aioi-native-double-shared")
                throw std::runtime_error("Uncached verification must retain independent BEAGLE");
            near(likelihood.evaluate(tree),expected);
            if(phase==0) {near(legacy.evaluate(tree),expected);++checks;}
            near(independent.evaluate(tree),expected);
            const auto edge=tree.nodes[tree.root].children.front();
            near(likelihood.edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),expected);
            checks+=3;
        }
    }
    std::cout<<checks<<" shared-root boundary/lifecycle comparisons passed\n";
}
}
int main() {try {run();return 0;} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
