#include "aioi/history_io.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/input.hpp"
#include <iostream>

int main(int argc, char** argv) {
    if(argc!=3) return 2;
    const auto tree=aioi::parse_newick(aioi::read_text(argv[1]),false);
    const auto species=aioi::parse_newick("S;",true);
    const auto rounds=std::stoi(argv[2]);
    std::size_t size=0;
    for(int i=0;i<rounds;++i) {
        const auto state=aioi::fixed_history_state(species,tree,{},{},{.4,0,.1},"uniform",true,0,"DL",-1,"substitutions");
        if(rounds==1) {std::cout<<state.dump()<<'\n';return 0;}
        size+=state.at("gene_tree").string().size();
    }
    std::cout<<size<<'\n';
}
