#pragma once

#include <cstddef>

namespace aioi::detail {
// The sampler checks its current size before insertion. It can therefore
// construct one more expression than the quotient of the cell budget.
constexpr std::size_t event_expression_limit(std::size_t species_nodes) noexcept {
    return 8'000'000/species_nodes;
}

constexpr bool event_expression_limit_unavoidable(std::size_t species_nodes, std::size_t gene_nodes) noexcept {
    // Each reachable node in a validated binary tree needs its own F
    // expression. Rerooting preserves the node count.
    return species_nodes && gene_nodes>event_expression_limit(species_nodes)+1;
}
}
