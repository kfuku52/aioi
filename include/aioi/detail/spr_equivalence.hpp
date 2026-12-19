#pragma once
#include "aioi/tree.hpp"
#include <map>
#include <utility>
#include <vector>

namespace aioi::detail {
// Within a small subtree the pruned clade and the residual clade
// determine the reconciliation for every target. Keep labels by
// species and preserve the correspondence of residual target edges.
class CutEquivalence {
public:
    static constexpr std::size_t limit=31;
    void prepare(const Tree& tree,const std::vector<NodeId>& order,const std::vector<NodeId>& species,
                 std::size_t states) {
        const auto n=order.size();
        position_.resize(n);
        route_.assign(n,{});
        std::vector<std::size_t> size(n,1);
        for(std::size_t j=0;j<n;++j) {
            const auto id=order[j];
            position_[id]=j;
            route_[id].representative=id;
            for(auto c:tree.nodes[id].children) size[id]+=size[c];
        }
        // Postorder species labels with a distinct symbol for internal
        // nodes are a lossless encoding of a rooted binary tree.
        struct Shape { std::vector<NodeId> code,nodes; };
        for(auto anchor:order) {
            const auto above=tree.nodes[anchor].parent;
            if(size[anchor]<3 || size[anchor]>limit || (above && size[*above]<=limit)) continue;
            const auto begin=position_[anchor]+1-size[anchor];
            std::map<std::vector<NodeId>,std::pair<NodeId,std::vector<NodeId>>> seen;
            for(auto j=begin;j<position_[anchor];++j) {
                const auto cut=order[j],parent=*tree.nodes[cut].parent;
                if(parent==tree.root) continue;
                const auto& children=tree.nodes[parent].children;
                const auto sibling=children[children.front()==cut?1:0];
                const auto encode=[&](auto&& self,NodeId id)->Shape {
                    if(id==parent) id=sibling;
                    const auto& c=tree.nodes[id].children;
                    if(c.empty()) return {{species[id]},{id}};
                    auto a=self(self,c[0]),b=self(self,c[1]);
                    if(b.code<a.code) std::swap(a,b);
                    a.code.insert(a.code.end(),b.code.begin(),b.code.end());
                    a.nodes.insert(a.nodes.end(),b.nodes.begin(),b.nodes.end());
                    a.code.push_back(states);
                    a.nodes.push_back(id);
                    return a;
                };
                auto key=encode(encode,cut).code;
                auto rest=encode(encode,anchor);
                key.push_back(states+1);
                key.insert(key.end(),rest.code.begin(),rest.code.end());
                auto [it,fresh]=seen.try_emplace(std::move(key),cut,std::move(rest.nodes));
                if(fresh) continue;
                auto& r=route_[cut];
                r.representative=it->second.first;
                r.begin=begin;
                r.targets.resize(size[anchor]);
                for(std::size_t k=0;k<rest.nodes.size();++k)
                    r.targets[position_[rest.nodes[k]]-begin]=it->second.second[k];
                route_[r.representative].reuse=true;
            }
        }
        saved_.assign(limit,{});
    }
    NodeId representative(NodeId id) const { return route_[id].representative; }
    NodeId target(NodeId cut,NodeId id) const {
        const auto& r=route_[cut];
        if(position_[id]<r.begin) return id;
        const auto j=position_[id]-r.begin;
        return j<r.targets.size()?r.targets[j]:id;
    }
    std::size_t slot(NodeId id) const { return position_[id]%limit; }
    void retain(NodeId id,std::vector<double>& scores) {
        if(route_[id].reuse) saved_[slot(id)]={id,std::move(scores)};
    }
    const std::vector<double>* lookup(NodeId id) const {
        const auto& r=saved_[slot(id)];
        return id==r.first && !r.second.empty() ? &r.second : nullptr;
    }
private:
    struct Route {
        NodeId representative;
        std::size_t begin=0;
        std::vector<NodeId> targets;
        bool reuse=false;
    };
    std::vector<Route> route_;
    std::vector<std::size_t> position_;
    std::vector<std::pair<NodeId,std::vector<double>>> saved_;
};
}
