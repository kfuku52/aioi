// Adversarial producer-identity audit: equal revisions, different branch states.
#include "aioi/search.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
std::string tree(unsigned a,unsigned b) {
    if(b-a==1) return "g"+std::to_string(a)+":0.1";
    const auto m=(a+b)/2;return "("+tree(a,m)+","+tree(m,b)+"):0.1";
}
}
int main() {try {
    unsigned checks=0;
    for(unsigned tips:{8U,1000U}) {
        auto first_tree=aioi::parse_newick(tree(0,tips)+";",false),second_tree=first_tree;
        for(auto& node:second_tree.nodes) if(node.parent) node.length=.21;
        std::string fasta;for(unsigned i=0;i<tips;++i) {
            fasta+=">g"+std::to_string(i)+"\n";
            for(unsigned site=0;site<4;++site) fasta+="ACGT"[(i+site)%4];fasta+='\n';
        }
        const auto alignment=aioi::parse_fasta(fasta,"dna");
        const auto model=aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna);
        aioi::SequenceLikelihood full(alignment,model,true,true),fresh(alignment,model,true,true);
        aioi::NniCandidates first(first_tree),second(second_tree);
        for(unsigned step=0;step<8;++step) {
            if(!first.next()||!second.next()) throw std::runtime_error("Missing owner-switch candidate");
            for(auto* producer:{&first,&second}) {
                const double expected=full.evaluate(producer->tree()),actual=fresh.evaluate(producer->view());
                if(!std::isfinite(actual)||std::bit_cast<std::uint64_t>(actual)!=std::bit_cast<std::uint64_t>(expected))
                    throw std::runtime_error("Equal revision from another producer reused a different branch state");
                ++checks;
            }
        }
    }
    std::cout<<"{\"status\":\"pass\",\"exact_checks\":"<<checks<<"}\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
