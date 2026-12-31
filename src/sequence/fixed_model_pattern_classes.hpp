#pragma once

#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <new>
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
        std::size_t size() const { return masks.empty() ? children.size() : masks.size(); }
    };
    std::vector<NodeId> order;
    std::vector<NodeClasses> nodes;
    std::vector<std::size_t> slot_sizes;
    std::vector<ClassId> root_classes;
    // Like the child pairs, this map depends only on the fixed tree and
    // observations. Flat-scale trials share it across independent models.
    std::vector<ClassId> scale_classes;

    FixedModelPatternClasses(const Tree& tree, std::span<const std::vector<std::uint64_t>> masks,
                             const std::map<std::string, std::size_t>& taxa,
                             bool flat_scales = false)
        : order(postorder(tree)), nodes(tree.nodes.size()) {
        if (flat_scales) scale_classes.reserve(masks.size() * (taxa.size() - 1));
        std::vector<std::size_t> available;
        std::vector<std::vector<ClassId>> site_classes;
        std::unordered_map<std::uint64_t, ClassId> classes;
        // Reuse one bounded table during planning. At most one new key
        // per site leaves at least half of the slots vacant. Each node
        // owns a distinct generation, including tips with mask keys.
        struct Slot {
            std::uint64_t key;
            NodeId node;
            ClassId index;
        };
        std::vector<Slot> slots;
        if (masks.size() <= 4096) {
            try {
                slots.resize(2 * std::bit_ceil(masks.size()), Slot{0, tree.nodes.size(), 0});
            } catch (const std::bad_alloc&) {
                // Retain the original planner on allocation failure.
            }
        }
        if (slots.empty()) classes.reserve(masks.size());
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
            auto intern = [&](std::uint64_t key, std::size_t count) {
                const auto next = static_cast<ClassId>(count);
                if (slots.empty()) return classes.try_emplace(key, next).first->second;
                const auto mixed = (key ^ (key >> 29)) * UINT64_C(0x9e3779b97f4a7c15);
                const auto mask = slots.size() - 1;
                auto i = (mixed >> 32) & mask;
                while (slots[i].node == id && slots[i].key != key) i = (i + 1) & mask;
                if (slots[i].node != id) slots[i] = {key, id, next};
                return slots[i].index;
            };
            if (node.leaf()) {
                const auto taxon = taxa.at(node.label);
                for (std::size_t site = 0; site < destination.size(); ++site) {
                    const auto mask = masks[site][taxon];
                    const auto index = intern(mask, entry.masks.size());
                    if (index == entry.masks.size()) entry.masks.push_back(mask);
                    destination[site] = index;
                }
            } else {
                if (node.children.size() != 2) unsupported("Sequence likelihood requires a binary tree");
                const auto left = nodes[node.children[0]].slot;
                const auto right = nodes[node.children[1]].slot;
                for (std::size_t site = 0; site < destination.size(); ++site) {
                    const ChildClasses pair{site_classes[left][site], site_classes[right][site]};
                    const auto key = (std::uint64_t{pair[0]} << 32) | pair[1];
                    const auto index = intern(key, entry.children.size());
                    if (index == entry.children.size()) entry.children.push_back(pair);
                    destination[site] = index;
                }
                // Flat log scales are added in internal postorder for every
                // global pattern, even when several use the same local row.
                if (flat_scales)
                    scale_classes.insert(scale_classes.end(), destination.begin(), destination.end());
                available.push_back(left);
                available.push_back(right);
            }
            const auto count = node.leaf() ? entry.masks.size() : entry.children.size();
            slot_sizes[entry.slot] = std::max(slot_sizes[entry.slot], count);
        }
        root_classes = std::move(site_classes[nodes[tree.root].slot]);
    }
};
}
