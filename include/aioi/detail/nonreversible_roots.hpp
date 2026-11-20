#pragma once
#include "aioi/likelihood.hpp"
#include <map>

namespace aioi::detail {
// Conditional log sequence likelihood at the midpoint of each unrooted edge,
// marginalised over a family-local stationary circulation on A-C-G-T-A.
using EdgeLogLikelihoods = std::map<std::pair<NodeId,NodeId>,double>;
EdgeLogLikelihoods circulation_roots(const Tree&,const Patterns&,const Substitution&,
                                    double verified_reversible_log_likelihood);
// The final-tree report can integrate all three undirected four-base cycles.
EdgeLogLikelihoods final_circulation_roots(const Tree&,const Patterns&,const Substitution&,
                                          double reversible,unsigned cycles,double& single_cycle_at_root);
}
