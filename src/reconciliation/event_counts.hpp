#pragma once

#include "aioi/error.hpp"
#include "aioi/history.hpp"
#include "aioi/json.hpp"

#include <cstdint>
#include <string_view>

namespace aioi::detail {

// An X1 rotation permutes the three boundary clades. Their species
// partition is invariant to the resolution and the child ordering.
enum class XScope { within, two, overlap, disjoint };
inline constexpr std::array<const char*,4> x_scope_names{
    "within_species", "two_species", "overlapping_species", "disjoint_species"
};

struct BoundarySpecies {
    std::map<std::string_view,NodeId> first;
    bool overlap=false;

    void add(std::string_view species, NodeId boundary) {
        auto [it,inserted]=first.emplace(species,boundary);
        if(!inserted && it->second!=boundary) overlap=true;
    }
    XScope scope() const {
        if(first.size()==1) return XScope::within;
        if(first.size()==2) return XScope::two;
        return overlap ? XScope::overlap : XScope::disjoint;
    }
};

inline XScope x_scope(const Tree& tree, const std::map<std::string,std::string>& mapping,
                      const HistoryBlock& block) {
    BoundarySpecies species;
    std::vector<NodeId> pending;
    for(auto root:block.boundary) {
        pending.push_back(root);
        while(!pending.empty()) {
            const auto id=pending.back();
            pending.pop_back();
            const auto& node=tree.nodes.at(id);
            if(node.leaf()) {
                const auto mapped=mapping.find(node.label);
                if(mapped==mapping.end()) invalid("Missing X1 boundary species");
                species.add(mapped->second,root);
            } else pending.insert(pending.end(),node.children.begin(),node.children.end());
        }
    }
    return species.scope();
}

// The same projection for one representative derivation and for sums of
// unthresholded draws. A T1 contributes to both T and the empty boundaries.
struct EventCounts {
    std::uint64_t d=0,t1=0,t2=0,empty=0;
    std::array<std::uint64_t,4> x{};

    void add(HistoryKind kind) {
        switch(kind) {
            case HistoryKind::duplication: ++d; break;
            case HistoryKind::transfer: ++t2; break;
            case HistoryKind::hidden_transfer: ++t1; ++empty; break;
            case HistoryKind::hidden_speciation: ++empty; break;
            case HistoryKind::leaf: case HistoryKind::speciation: break;
        }
    }
    void add(XScope scope) { ++x[static_cast<unsigned>(scope)]; }

    Json report(double divisor=1.) const {
        Json::Object scopes;
        std::uint64_t total=0;
        for(std::size_t i=0;i<x.size();++i) {
            scopes[x_scope_names[i]]=double(x[i])/divisor;
            total+=x[i];
        }
        return Json::Object{{"D",double(d)/divisor},{"T",double(t1+t2)/divisor},
            {"T1",double(t1)/divisor},{"T2",double(t2)/divisor},
            {"empty_boundaries",double(empty)/divisor},{"X",double(total)/divisor},
            {"X_by_scope",std::move(scopes)}};
    }
};
} // namespace aioi::detail
