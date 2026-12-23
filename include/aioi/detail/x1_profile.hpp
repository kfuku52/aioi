#pragma once

#include "aioi/json.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"

namespace aioi::detail {
// An evaluation point is retained even when a flat coordinate is reported as null.
struct X1Point { double shared=0,within=0,mixed=0; };
Json x1_copy_background(const Tree&);
Json x1_root_mixture(const UndatedDtl&,const Tree&);
Json profile_x1_scopes(const UndatedDtl&,const Tree&,double fitted_eta,double fitted_log_likelihood,
                       X1Point* point=nullptr);
Json x1_scope_nni(const UndatedDtl&,const Tree&,const Alignment&,const Substitution&,
                  double log_sequence,const X1Point&,const Json& profile);
}
