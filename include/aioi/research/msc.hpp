#pragma once
#include "aioi/input.hpp"

namespace aioi::research {
struct MscTopologyScore {
    double log_probability=0;
    std::size_t maximum_states=0,uniformization_steps=0;
};
// Experimental reference only: one haploid sample per species, 2..8 species,
// explicit coalescent-unit branches (0..100), infinite ancestral population.
// Integrates unranked gene-tree topologies; does not implement D/T/L or CNH.
MscTopologyScore msc_topology_probability(const Tree& species,const Tree& gene,
    const std::map<std::string,std::string>& mapping);
}
