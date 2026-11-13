#include "aioi/derivation.hpp"
#include "aioi/input.hpp"
#include "aioi/sha256.hpp"
#include <iostream>

int main(int argc, char** argv) {
    if(argc!=3) return 2;
    const auto tree=aioi::parse_newick(aioi::read_text(argv[1]),false);
    const auto rounds=std::stoi(argv[2]);
    std::size_t checksum=0;
    for(int i=0;i<rounds;++i) {
        const auto ids=aioi::detail::derivation_node_ids(tree,"G");
        if(rounds==1) {
            for(const auto& id:ids) std::cout<<id<<'\n';
        } else {
            checksum+=ids.at(tree.root).size()+static_cast<unsigned char>(ids.front().back());
        }
    }
    if(rounds!=1) std::cout<<checksum<<'\n';
}
