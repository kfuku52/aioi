#pragma once
#include "aioi/likelihood.hpp"

namespace aioi::detail {
// The search owns one scratch buffer per sweep. This view lives only until
// the next coordinate, while the prepared edge is immutable.
class BranchTrials {
    const EdgeLikelihood& edge_;
    const double* packed_=nullptr;
public:
    BranchTrials(const EdgeLikelihood&,std::vector<double>* scratch);
    double evaluate(double length) const {return edge_.evaluate_impl(length,packed_);}
    std::array<double,3> derivatives(double length) const {return edge_.derivatives_impl(length,packed_);}
};
}
