#include "aioi/likelihood.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>

namespace {
std::size_t checks=0;
void near(double actual,double expected,double absolute=1e-8,double relative=0) {
    ++checks;
    if(!std::isfinite(actual)||!std::isfinite(expected)||
       std::abs(actual-expected)>absolute+relative*std::abs(expected))
        throw std::runtime_error("Native workspace disagrees with independent pruning");
}
std::string subtree(unsigned lo,unsigned hi) {
    if(hi-lo==1) return "t"+std::to_string(lo)+":"+(lo%3==0?"0":"0.17");
    const auto mid=(lo+hi)/2;
    return "("+subtree(lo,mid)+","+subtree(mid,hi)+"):0.13";
}
void run() {
    const auto original=aioi::parse_newick(subtree(0,16)+";",false);
    for(const std::string model:{"GTR+G4+I","LG+G4+I","WAG+G8+I"}) {
        const bool aa=model[0]!='G';const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";
        std::string fasta;
        for(unsigned taxon=0;taxon<16;++taxon) {
            fasta+=">t"+std::to_string(taxon)+"\n";
            for(unsigned site=0;site<256;++site) {
                unsigned code;
                if(taxon<8) code=(site%5+taxon%2)%static_cast<unsigned>(alphabet.size());
                else if(aa) code=(taxon%2?site/20:site)%20;
                else code=(site>>(2*((taxon-8)%4)))%4;
                fasta+=site%17==0?'A':site%31==0?(aa?'X':'N'):alphabet[code];
            }
            fasta+='\n';
        }
        const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
        const auto patterns=aioi::compress_patterns(alignment);
        if(patterns.masks.size()<64) throw std::runtime_error("Repeat fixture must retain at least64 global patterns");
        aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
        auto substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);
        aioi::SequenceLikelihood likelihood(alignment,substitution);auto tree=original;
        for(unsigned phase=0;phase<8;++phase) {
            auto ids=aioi::postorder(tree);ids.pop_back();
            if(phase==1) {tree.nodes[ids[0]].length=.37;tree.nodes[ids[6]].length=.41;}
            if(phase==2) tree=aioi::nni_neighbors(tree).at(3);
            if(phase==3) {parameters.gamma_shape=1.23;parameters.invariant_fraction=.9;substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);likelihood.set_substitution(substitution);}
            if(phase==4) {tree=original;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);likelihood.set_substitution(substitution);}
            if(phase==5) likelihood.release_workspace();
            if(phase==6) {std::vector<aioi::NodeId> tips;for(auto id:ids)if(tree.nodes[id].leaf())tips.push_back(id);std::swap(tree.nodes[tips[1]].label,tree.nodes[tips[12]].label);}
            if(phase==7) {
                auto previous=tree;std::vector<aioi::NodeId> permutation(tree.nodes.size());std::iota(permutation.begin(),permutation.end(),0);std::reverse(permutation.begin(),permutation.end());tree.root=permutation[previous.root];
                for(std::size_t i=0;i<previous.nodes.size();++i) {auto node=previous.nodes[i];if(node.parent)node.parent=permutation[*node.parent];for(auto& child:node.children)child=permutation[child];tree.nodes[permutation[i]]=std::move(node);}
            }
            ids=aioi::postorder(tree);ids.pop_back();const auto derivative_edge=ids[5];tree.nodes[derivative_edge].length=.23;
            const double expected=aioi::reference_sequence_log_likelihood(tree,patterns,substitution);
            near(likelihood.evaluate(tree),expected);
            for(std::size_t j=0;j<ids.size();j+=7) near(likelihood.edge_likelihood(tree,ids[j]).evaluate(tree.nodes[ids[j]].length.value()),expected);
            const auto profile=likelihood.edge_likelihood(tree,derivative_edge);const auto derivative=profile.derivatives(.23);near(derivative[0],expected);
            constexpr double h=1e-4;auto plus=tree,minus=tree;plus.nodes[derivative_edge].length=.23+h;minus.nodes[derivative_edge].length=.23-h;
            const double right=aioi::reference_sequence_log_likelihood(plus,patterns,substitution),left=aioi::reference_sequence_log_likelihood(minus,patterns,substitution);
            near(derivative[1],(right-left)/(2*h),1e-4,1e-5);
            near(derivative[2],(right-2*expected+left)/(h*h),.05,1e-3);
        }
    }
}
}
int main(){try{run();std::cout<<checks<<" independent workspace checks passed\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
