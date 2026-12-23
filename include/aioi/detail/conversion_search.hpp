#pragma once

#include "aioi/json.hpp"
#include "aioi/search.hpp"

namespace aioi::detail {
struct ConversionSearch {
    const Tree& species;
    const Alignment& alignment;
    const Substitution& model;
    const std::map<std::string,std::string>& mapping;
    std::string mode;
    double length,distance;
    bool use_guide=false,local_nni=false;
    double mixture(const Tree&,const JointScore&,bool verify) const;
    Json run(SearchResult&,Tree,SearchModel&,const SearchOptions&) const;
};
}
