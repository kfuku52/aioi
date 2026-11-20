// Score one fixed genealogy on each distinct ancestral locus scaffold.
#include "aioi/reconciliation.hpp"
#include <iomanip>
#include <iostream>
#include <string>
int main(int argc,char** argv) try {
    if (argc!=7) return 2;
    const auto tree=aioi::parse_newick(aioi::read_text(argv[1]),false);
    const auto mapping=aioi::parse_mapping(aioi::read_text(argv[2]));
    const aioi::DtlParameters rates{std::stod(argv[3]),std::stod(argv[4]),std::stod(argv[5])};
    const auto eta=std::stod(argv[6]);
    std::cout<<std::setprecision(17);
    for (std::string line;std::getline(std::cin,line);) {
        const auto species=aioi::parse_newick(line,true);
        const auto quality=aioi::validate_quality({},species.leaf_labels(),{});
        aioi::UndatedDtl engine(species,quality,mapping,rates,"uniform",true);
        std::cout<<engine.evaluate(tree,eta).log_likelihood<<"\n";
    }
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}
