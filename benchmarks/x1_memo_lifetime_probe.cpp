#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"

#include <bit>
#include <chrono>
#include <cstdint>
#include <iostream>

int main(int argc,char** argv) {
    if(argc!=4) return 2;
    const auto species=aioi::parse_newick(aioi::read_text("data/species.nwk"),false);
    const auto gene=aioi::parse_newick(aioi::read_text("data/gene.nwk"),false);
    const auto mapping=aioi::parse_mapping(aioi::read_text("data/mapping.tsv"));
    const auto quality=aioi::validate_quality(std::nullopt,species.leaf_labels(),{});
    const double transfer=std::stod(argv[1]),eta=std::stod(argv[2]);
    const bool low=std::string_view(argv[3])=="low";
    aioi::InsideCacheBudget budget(low?aioi::InsideCacheLimits{1u<<20,64}:aioi::InsideCacheLimits{});
    aioi::UndatedDtl backend(species,quality,mapping,{.4,transfer,.2});
    for(unsigned repetition=0;repetition<2;++repetition) {
        const auto start=std::chrono::steady_clock::now();
        const auto score=backend.evaluate(gene,eta);
        const auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        const auto cache=backend.cache_statistics();
        const auto solver=backend.linear_solver_statistics();
        std::cout<<std::hex<<std::bit_cast<std::uint64_t>(score.log_likelihood)<<' '
                 <<std::bit_cast<std::uint64_t>(score.log_unconditional)<<' '
                 <<std::bit_cast<std::uint64_t>(score.log_ascertainment_correction)<<std::dec<<' '
                 <<score.bilinear_operations<<' '<<cache.subtree_hits<<' '<<cache.raw_join_hits<<' '
                 <<cache.joins<<' '<<cache.lru_evictions<<' '<<cache.entries<<' '<<cache.bytes<<' '
                 <<cache.clears<<' '<<cache.topology_builds<<' '<<cache.topology_reuses<<' '
                 <<cache.metadata_entries<<' '<<cache.directional_hits<<' '<<cache.directional_stores<<' '
                 <<cache.directional_evictions<<' '<<cache.directional_peak_bytes<<' '
                 <<solver.iterative<<' '<<solver.dense<<' '<<solver.triangular<<' '<<solver.structured<<'\n';
        std::cerr<<"eval "<<repetition<<" wall "<<elapsed<<'\n';
    }
}
