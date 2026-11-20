// Isolated timing of the post-search all-edge calculation on a fixed tree.
#include "aioi/detail/nonreversible_roots.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>

#ifdef AIOI_PREVIOUS_CIRCULATION
namespace aioi::detail {
EdgeLogLikelihoods circulation_roots(const Tree&,const Alignment&,const Substitution&);
}
#endif

int main(int argc,char** argv) {
    if(argc!=3) return 2;
    const auto tree=aioi::parse_newick(aioi::read_text(argv[1]),false);
    const auto alignment=aioi::parse_fasta(aioi::read_text(argv[2]),"dna");
    const auto model=aioi::make_substitution(aioi::parse_model("JC",alignment.datatype),alignment.datatype);
    aioi::SequenceLikelihood verified(alignment,model,false);
    const auto ll=verified.evaluate(tree);
    auto calculate=[&] {
#ifdef AIOI_PREVIOUS_CIRCULATION
        return aioi::detail::circulation_roots(tree,alignment,model);
#else
        return aioi::detail::circulation_roots(tree,verified.compressed_patterns(),model,ll);
#endif
    };
    const auto scores=calculate();
    auto start=std::chrono::steady_clock::now();
    for(int i=0;i<7;++i) if(calculate()!=scores) return 1;
    const auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()/7;
    std::cout<<std::setprecision(17)<<elapsed;
    for(const auto& [edge,score]:scores) std::cout<<" "<<score;
    std::cout<<"\n";
}
