#pragma once
#include "aioi/json.hpp"
#include "aioi/reconciliation.hpp"

namespace aioi::detail {
// Conditional on the number of labelled gene copies of one species.
Json x1_beta_profile(const Tree& tree);
}
