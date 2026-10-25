#include "aioi/detail/recipient_ranges.hpp"
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>

namespace {
std::string text(unsigned a,unsigned b,bool ladder) {
    if(b-a==1) return "s"+std::to_string(a);
    const auto m=ladder?b-1:(a+b)/2;
    return "("+text(a,m,ladder)+","+text(m,b,ladder)+")";
}
aioi::Tree permute(const aioi::Tree& original,std::mt19937& rng) {
    auto result=original;std::vector<aioi::NodeId> ids(original.nodes.size());
    std::iota(ids.begin(),ids.end(),0);std::shuffle(ids.begin(),ids.end(),rng);
    result.root=ids[original.root];
    for(aioi::NodeId i=0;i<ids.size();++i) {
        auto node=original.nodes[i];
        if(node.parent) node.parent=ids[*node.parent];
        for(auto& child:node.children) child=ids[child];
        result.nodes[ids[i]]=std::move(node);
    }
    return result;
}
}
int main() {try {
    std::mt19937 rng(2026102506);std::size_t checks=0;
    for(unsigned invalid=0;invalid<3;++invalid) {
        auto tree=invalid==0?aioi::Tree{}:aioi::parse_newick("(a,b);",true);
        if(invalid==1) tree.root=tree.nodes.size();
        if(invalid==2) tree.nodes[tree.root].children[0]=tree.nodes.size();
        bool rejected=false;
        try {const aioi::detail::RecipientRanges ranges(tree);}catch(const std::out_of_range&) {rejected=true;}
        if(!rejected) throw std::runtime_error("Invalid recipient topology did not preserve bounds rejection");
        ++checks;
    }
    for(unsigned tips:{1U,2U,4U,32U,64U,128U,1000U}) for(bool ladder:{false,true}) {
        if(ladder&&tips>128) continue;
        const auto original=aioi::parse_newick(text(0,tips,ladder)+";",true);
        for(const auto& tree:{original,permute(original,rng)}) {
            const aioi::detail::RecipientRanges ranges(tree);
            auto ancestor=[&](aioi::NodeId a,aioi::NodeId b) {
                while(true) {if(a==b) return true;if(!tree.nodes[b].parent) return false;b=*tree.nodes[b].parent;}
            };
            for(aioi::NodeId i=0;i<tree.nodes.size();++i) {
                std::vector<aioi::NodeId> expected,actual;
                for(aioi::NodeId j=0;j<tree.nodes.size();++j) if(!ancestor(i,j)&&!ancestor(j,i)) expected.push_back(j);
                for(auto j:ranges[i]) actual.push_back(j);
                if(actual!=expected||ranges[i].size()!=expected.size()||ranges[i].empty()!=expected.empty())
                    throw std::runtime_error("Recipient range differs from independent ordered parent-chain oracle");
                ++checks;
            }
        }
    }
    std::cout<<checks<<" ordered recipient ranges match independent membership, sizes and empty boundaries\n";
    return 0;
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
