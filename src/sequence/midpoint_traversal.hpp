#pragma once
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>

namespace aioi::detail {
struct MidpointTraversal {
    struct Edge {NodeId a,b;double length;};
    struct InternalSend {std::size_t side;std::vector<std::size_t> incoming;};
    struct TipSend {std::size_t side,column;};
    std::vector<Edge> edges;
    std::vector<InternalSend> internal;
    std::vector<TipSend> tips;
    MidpointTraversal(const Tree& tree,const Patterns& patterns) {
        const auto& root=tree.nodes.at(tree.root);
        if(root.children.size()!=2) unsupported("Midpoint scoring requires a fitted binary tree");
        // side 2e refers to endpoint a; 2e+1 refers to b.
        std::vector<std::vector<std::size_t>> incident(tree.nodes.size());
        auto add=[&](NodeId a,NodeId b,double length) {
            incident[a].push_back(2*edges.size());
            incident[b].push_back(2*edges.size()+1);
            edges.push_back({a,b,length});
        };
        auto length=[&](NodeId id){return tree.nodes[id].length.value_or(.1);};
        for (NodeId id=0;id<tree.nodes.size();++id) {
            const auto p=tree.nodes[id].parent;
            if (p && *p!=tree.root) add(*p,id,length(id));
        }
        const auto a=root.children[0],b=root.children[1];
        add(a,b,length(a)+length(b));
        auto vertex=[&](std::size_t side) {return side%2 ? edges[side/2].b : edges[side/2].a;};
        std::vector<NodeId> order{a};
        std::vector<std::size_t> parent_side(tree.nodes.size(),2*edges.size());
        for (std::size_t i=0;i<order.size();++i) {
            const auto u=order[i];
            for (auto side:incident[u]) if (side!=parent_side[u]) {
                const auto v=vertex(side^1);
                parent_side[v]=side^1;
                order.push_back(v);
            }
        }
        std::vector<std::size_t> tip(tree.nodes.size(),patterns.taxa.size());
        for (const auto v:order) if (tree.nodes[v].leaf()) {
            auto it=std::lower_bound(patterns.taxa.begin(),patterns.taxa.end(),tree.nodes[v].label);
            if (it==patterns.taxa.end() || *it!=tree.nodes[v].label) invalid("Circulation tree/alignment tip mismatch");
            tip[v]=static_cast<std::size_t>(it-patterns.taxa.begin());
        }
        // Resolve traversal dependencies once across all patterns and generators.
        auto schedule=[&](NodeId u,std::size_t side) {
            if (tree.nodes[u].leaf()) {tips.push_back({side,tip[u]});return;}
            auto& step=internal.emplace_back(InternalSend{side,{}});
            for (auto other:incident[u]) if (other!=side) step.incoming.push_back(other^1);
        };
        for (auto it=order.rbegin();it!=order.rend()-1;++it) schedule(*it,parent_side[*it]);
        for (auto v:order) for (auto side:incident[v]) if (side!=parent_side[v]) schedule(v,side);
    }
};
}
