#pragma once
#include <cstddef>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace aioi {
using NodeId = std::size_t;
struct Node {
    std::string label;
    std::optional<double> length;
    std::vector<NodeId> children;
    std::optional<NodeId> parent;
    [[nodiscard]] bool leaf() const noexcept { return children.empty(); }
};
struct Tree {
    std::vector<Node> nodes;
    NodeId root = 0;
    bool unrooted = false;
    [[nodiscard]] std::vector<std::string> leaf_labels() const;
};
Tree parse_newick(std::string_view text, bool species_tree);
double validate_ultrametric(const Tree& tree, double tolerance = 1e-8);
}

