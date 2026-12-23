#pragma once
#include "aioi/json.hpp"
#include "aioi/reconciliation.hpp"

namespace aioi::detail {
// Conditional on the number of labelled gene copies of one species.
Json x1_beta_profile(const Tree& tree);

struct X1Component {
    double weight,within,mixed,slope;
    std::optional<double> beta;
};
std::vector<X1Component> parse_x1_prior(const Json&,std::size_t represented_species);
Json x1_posterior(const Tree&,const std::map<std::string,std::string>&,const UndatedDtl&,
                  const std::vector<X1Component>&,std::size_t draws,std::uint32_t seed,
                  std::optional<std::size_t> primary_representative);
Inside x1_sum(const std::vector<std::pair<double,Inside>>& terms);
}
