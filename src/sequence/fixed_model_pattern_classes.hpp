#pragma once

#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <span>
#include <unordered_map>

namespace aioi::detail {

// Within a fixed subtree two sites share an exact conditional likelihood when
// their observations match at all its tips. Model and branch parameters do not
// enter these classes. Only buffers whose values are still needed by a parent
// are live during the postorder traversal.
struct FixedModelPatternClasses {
    using ClassId = std::uint32_t;
    using ChildClasses = std::array<ClassId, 2>;

    struct NodeClasses {
        std::size_t slot = 0;
        std::vector<std::uint64_t> masks;
        std::vector<ChildClasses> children;
    };
    std::vector<NodeId> order;
    std::vector<NodeClasses> nodes;
    std::vector<std::size_t> slot_sizes;
    std::vector<ClassId> root_classes;

    FixedModelPatternClasses(const Tree& tree, std::span<const std::vector<std::uint64_t>> masks,
                             const std::map<std::string, std::size_t>& taxa)
        : order(postorder(tree)), nodes(tree.nodes.size()) {
        std::vector<std::size_t> available;
        std::vector<std::vector<ClassId>> site_classes;
        std::unordered_map<std::uint64_t, ClassId> classes;
        classes.reserve(masks.size());
        for (const NodeId id : order) {
            const auto& node = tree.nodes[id];
            auto& entry = nodes[id];
            if (available.empty()) {
                entry.slot = site_classes.size();
                site_classes.emplace_back(masks.size());
                slot_sizes.push_back(0);
            } else {
                entry.slot = available.back();
                available.pop_back();
            }
            auto& destination = site_classes[entry.slot];
            classes.clear();
            if (node.leaf()) {
                const auto taxon = taxa.at(node.label);
                for (std::size_t site = 0; site < destination.size(); ++site) {
                    const auto mask = masks[site][taxon];
                    const auto [it, added] = classes.try_emplace(mask, static_cast<ClassId>(classes.size()));
                    if (added) entry.masks.push_back(mask);
                    destination[site] = it->second;
                }
            } else {
                if (node.children.size() != 2) unsupported("Sequence likelihood requires a binary tree");
                const auto left = nodes[node.children[0]].slot;
                const auto right = nodes[node.children[1]].slot;
                for (std::size_t site = 0; site < destination.size(); ++site) {
                    const ChildClasses pair{site_classes[left][site], site_classes[right][site]};
                    const auto key = (std::uint64_t{pair[0]} << 32) | pair[1];
                    const auto [it, added] = classes.try_emplace(key, static_cast<ClassId>(classes.size()));
                    if (added) entry.children.push_back(pair);
                    destination[site] = it->second;
                }
                available.push_back(left);
                available.push_back(right);
            }
            slot_sizes[entry.slot] = std::max(slot_sizes[entry.slot], classes.size());
        }
        root_classes = std::move(site_classes[nodes[tree.root].slot]);
    }
};
}
