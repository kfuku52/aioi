#pragma once

#include "aioi/json.hpp"
#include "aioi/reconciliation.hpp"

namespace aioi::detail {
Json profile_x1_scopes(const UndatedDtl&,const Tree&,double fitted_eta,double fitted_log_likelihood);
}
