#pragma once
#include "aioi/tree.hpp"
#include <map>
#include <string>
#include <vector>

namespace aioi::research {
struct PopulationNode {
    std::vector<std::size_t> children;
    std::vector<std::string> samples;
    double length=0;
    bool founder_at_parent=false;
};
struct PopulationTree {
    std::vector<PopulationNode> nodes;
    std::size_t root=0;
};
struct CoalescentScore {
    double log_probability=0;
    double log_founder_condition=0;
    bool feasible=true;
};
// Native experimental model: <=8 labelled samples. Population-edge lengths
// are coalescent units and need not be ultrametric. Founder-marked edges require
// <=1 lineage at their parent; divide by the probability of all those constraints.
CoalescentScore coalescent_probability(const PopulationTree&,const Tree& gene);
PopulationTree species_populations(const Tree&,const std::map<std::string,std::string>&);
PopulationTree read_population_tsv(const std::string& text);
}
