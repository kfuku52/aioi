#pragma once
#include "aioi/likelihood.hpp"

namespace aioi::detail {
const std::vector<std::string>& sense_codons();
std::vector<double> empirical_codon_composition(const Alignment&, const Model&);
void build_codon_generator(Substitution&, const Model&, const SubstitutionParameters&);
}
