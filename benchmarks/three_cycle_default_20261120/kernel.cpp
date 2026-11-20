// One warm-up and seven complete all-edge scores on the same fitted tree.
#include "aioi/detail/nonreversible_roots.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>

int main(int argc,char** argv) {
    if (argc!=3) return 2;
    const auto tree=aioi::parse_newick(aioi::read_text(argv[1]),false);
    const auto alignment=aioi::parse_fasta(aioi::read_text(argv[2]),"dna");
    const auto model=aioi::make_substitution(aioi::parse_model("JC",alignment.datatype),alignment.datatype);
    aioi::SequenceLikelihood sequence(alignment,model,false);
    const auto reversible=sequence.evaluate(tree);
    auto calculate=[&] {
#ifdef AIOI_FROZEN_THREE_CYCLE_PROTOTYPE
        return aioi::detail::circulation_roots(tree,sequence.compressed_patterns(),model,reversible);
#else
        double at_root;
        return aioi::detail::final_circulation_roots(tree,sequence.compressed_patterns(),model,reversible,3,at_root);
#endif
    };
    const auto baseline=calculate();
    const auto start=std::chrono::steady_clock::now();
    for (unsigned rep=0;rep<7;++rep) if (calculate()!=baseline) return 1;
    const auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<std::setprecision(17)<<elapsed/7.;
    for (const auto& [edge,score]:baseline) std::cout<<' '<<score;
    std::cout<<'\n';
}
