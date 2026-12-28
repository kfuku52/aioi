#pragma once
#include "aioi/search.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>

namespace aioi::detail {
// Leave protected slots alone. Check before accessing the graft view.
inline bool can_check_native_lg_conflict(double midpoint,double floor) {
    return midpoint==-INFINITY && std::isfinite(floor);
}

inline bool native_lg_conflict(const Tree& source,const Tree& graft,const Patterns& patterns,
                               SprMove move) {
    const auto zero=[](const Node& node) {
        return node.length && (std::bit_cast<std::uint64_t>(*node.length)<<1)==0;
    };
    const auto& cut=graft.nodes[move.pruned];
    const auto& target=graft.nodes[move.target];
    // Both halves of a positive subnormal can round to zero. Require
    // an explicit source zero and exclude the sibling lengthened by suppression.
    if(!cut.parent || cut.parent!=target.parent || cut.parent!=source.nodes[move.pruned].parent ||
       !zero(cut) || !zero(target) ||
       !zero(graft.nodes[*cut.parent]) || !zero(source.nodes[move.target]) ||
       cut.parent==source.nodes[move.target].parent) return false;

    // Suppression adds the old parent edge to the sibling edge. A flushed
    // sum is not an identity unless both inputs were explicit zeros.
    const auto& parent=source.nodes[*cut.parent];
    const auto sibling=parent.children[parent.children[0]==move.pruned?1:0];
    if(zero(graft.nodes[sibling]) && (!zero(parent) || !zero(source.nodes[sibling]))) return false;

    // Every exact zero edge is identity in every class, including rate zero.
    // A partial component or pattern prefix can only miss a contradiction.
    std::array<std::uint64_t,64> common;
    common.fill(0xfffffu);
    const auto sites=std::min(common.size(),patterns.masks.size());
    unsigned remaining=64;
    const auto visit=[&](auto&& self,NodeId id,NodeId from)->bool {
        if(!remaining) return false;
        --remaining;
        const auto& node=graft.nodes[id];
        if(node.leaf()) {
            const auto it=std::ranges::lower_bound(patterns.taxa,node.label);
            if(it==patterns.taxa.end() || *it!=node.label) return false;
            const auto tip=static_cast<std::size_t>(it-patterns.taxa.begin());
            for(std::size_t j=0;j<sites;++j) {
                common[j]&=patterns.masks[j][tip];
                if(!common[j] && patterns.weights[j]>0. && std::isfinite(patterns.weights[j])) return true;
            }
        }
        for(auto child:node.children)
            if(child!=from && zero(graft.nodes[child]) && self(self,child,id)) return true;
        return node.parent && *node.parent!=from && zero(node) && self(self,*node.parent,id);
    };
    return visit(visit,*cut.parent,*cut.parent);
}
}
