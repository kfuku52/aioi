#pragma once
#include "aioi/detail/nonreversible_roots.hpp"

namespace aioi::detail {
struct DirectionalFit {
    std::vector<double> relative_rates;
    double projected_gradient = 0;
    size_t evaluations = 0;
};
using DirectionalFits = std::map<std::pair<NodeId,NodeId>,DirectionalFit>;
EdgeLogLikelihoods mixture_roots(const Tree&,const Patterns&,const Substitution&,double reversible,unsigned cycles);
EdgeLogLikelihoods directional_roots(const Tree&,const Patterns&,bool unrest,DirectionalFits&);
// Score one midpoint rooting at its saved UNREST fit, without optimization.
double fixed_unrest_score(const Tree&,const Patterns&,const std::vector<double>& relative_rates);
}
