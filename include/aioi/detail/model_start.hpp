#pragma once
#include "aioi/likelihood.hpp"

namespace aioi::detail {
void check_transfer_model(const Model&);
SubstitutionParameters parse_model_start(std::string_view, const Model&, const Alignment&);
// Some valid native estimates (e.g. a zero FreeRate category) cannot be
// represented by the strictly positive cross-program start format.
std::optional<std::string> format_model_start(const Model&, const SubstitutionParameters&, const Substitution&);
}
