#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include <algorithm>

namespace aioi {
RootCandidates::RootCandidates(const Tree& tree):candidate_(tree),root_(tree.root) {
    TimingScope timing(TimingPhase::root_generation);
    if(tree.nodes.at(root_).leaf()) {singleton_=true;return;}
    adjacent_.resize(tree.nodes.size());
    std::set<std::string> labels;
    for(auto id:postorder(tree)) {
        if(tree.nodes[id].leaf()&&!labels.insert(tree.nodes[id].label).second) deduplicate_=true;
        if(tree.nodes[id].parent) {
            const auto p=*tree.nodes[id].parent;const double length=tree.nodes[id].length.value_or(.1);
            adjacent_[id].emplace_back(p,length);adjacent_[p].emplace_back(id,length);
        }
    }
    if(tree.nodes[root_].children.size()==2) {
        const auto a=tree.nodes[root_].children[0],b=tree.nodes[root_].children[1];
        const double length=tree.nodes[a].length.value_or(.1)+tree.nodes[b].length.value_or(.1);
        auto remove=[&](NodeId x) {auto& edges=adjacent_[x];edges.erase(std::remove_if(edges.begin(),edges.end(),[&](const auto& e) {return e.first==root_;}),edges.end());};
        remove(a);remove(b);adjacent_[root_].clear();adjacent_[a].emplace_back(b,length);adjacent_[b].emplace_back(a,length);
    } else if(tree.unrooted&&tree.nodes[root_].children.size()==3) {
        root_=candidate_.nodes.size();candidate_.nodes.emplace_back();adjacent_.emplace_back();
    } else unsupported("Root search requires a binary rooted or unrooted tree");
    candidate_.root=root_;candidate_.unrooted=false;
    pending_.reserve(candidate_.nodes.size());
    // Unique labelled tips give distinct edge bipartitions, hence distinct roots.
    // No quadratic collection of canonical strings is needed for valid CLI data.
    // Preserve exact legacy deduplication for the duplicate-label native API case.
}
std::string RootCandidates::topology_key(const Tree& tree) {
    if(tree.nodes.at(tree.root).leaf()) return canonical_newick(tree,false);
    RootCandidates roots(tree);
    if(roots.deduplicate_) {
        // Duplicate leaf labels in a native caller may not specify a unique anchor.
        std::string best;
        while(roots.next()) {
            auto key=canonical_newick(roots.tree(),false);
            if(best.empty()||key<best) best=std::move(key);
        }
        return best;
    }
    // The pendant edge of a uniquely labelled leaf is invariant to rerooting
    // and to the order of the nodes or children. Root on that edge only.
    NodeId tip=tree.nodes.size();
    for(NodeId i=0;i<tree.nodes.size();++i) if(tree.nodes[i].leaf()&&
        (tip==tree.nodes.size()||tree.nodes[i].label<tree.nodes[tip].label)) tip=i;
    const NodeId neighbor=roots.adjacent_[tip].front().first;
    const auto [a,b]=std::minmax(tip,neighbor);
    roots.a_=a;
    const auto& edges=roots.adjacent_[a];
    const auto edge=std::find_if(edges.begin(),edges.end(),[b](const Edge& e){return e.first==b;});
    roots.edge_=static_cast<std::size_t>(edge-edges.begin());
    if(edge==edges.end()||!roots.next()) invalid("Missing anchor edge for unrooted topology");
    return canonical_newick(roots.tree(),false);
}
std::optional<std::size_t> RootCandidates::size() const {
    if(deduplicate_) return std::nullopt;
    if(adjacent_.empty()) return 1;
    std::size_t size=0;
    for(const auto& edges:adjacent_) size+=edges.size();
    return size/2;
}
bool RootCandidates::next() {
    TimingScope timing(TimingPhase::root_generation);
    traversal_.begin();
    if(singleton_) {singleton_=false;traversal_.prepare(candidate_);timing_count(TimingCounter::root_candidates);return true;}
    while(a_<adjacent_.size()) {
        if(edge_==adjacent_[a_].size()) {++a_;edge_=0;continue;}
        const auto [b,length]=adjacent_[a_][edge_++];
        if(a_>=b) continue;
        if(!initialized_) {
            for(auto& node:candidate_.nodes) {node.children.clear();node.parent.reset();node.length.reset();}
            candidate_.nodes[root_].label.clear();candidate_.nodes[root_].children={a_,b};
            pending_.clear();pending_.push_back({b,a_,root_,length*.5});pending_.push_back({a_,b,root_,length*.5});
            while(!pending_.empty()) {
                const auto p=pending_.back();pending_.pop_back();auto& node=candidate_.nodes[p.id];
                node.parent=p.parent;node.length=p.length;
                for(const auto& [next,d]:adjacent_[p.id]) if(next!=p.previous) node.children.push_back(next);
                for(auto i=adjacent_[p.id].rbegin();i!=adjacent_[p.id].rend();++i)
                    if(i->first!=p.previous) pending_.push_back({i->first,p.id,p.id,i->second});
            }
            initialized_=true;
        } else {
            const std::array<NodeId,2> old{candidate_.nodes[root_].children[0],candidate_.nodes[root_].children[1]};
            // Reroot only the old-root path. All off-path subtrees keep their
            // orientation. Immutable adjacency supplies exact legacy ordering
            // and the joined old-root edge length without reversed arithmetic.
            auto orient=[&](NodeId id,NodeId excluded,NodeId parent,double edge_length) {
                traversal_.touch(id);auto& node=candidate_.nodes[id];node.parent=parent;node.length=edge_length;node.children.clear();
                for(const auto& [next,d]:adjacent_[id]) if(next!=excluded) node.children.push_back(next);
            };
            if((a_==old[0]&&b==old[1])||(a_==old[1]&&b==old[0])) {
                orient(a_,b,root_,length*.5);orient(b,a_,root_,length*.5);
            } else {
                const auto down=candidate_.nodes[a_].parent==b?a_:b;
                auto up=down==a_?b:a_;auto previous=down,parent=root_;double edge_length=length*.5;
                orient(down,up,root_,length*.5);
                while(true) {
                    const auto old_parent=*candidate_.nodes[up].parent;const auto old_length=*candidate_.nodes[up].length;
                    orient(up,previous,parent,edge_length);
                    if(old_parent==root_) {
                        const auto other=old[0]==up?old[1]:old[0];
                        const auto edge=std::find_if(adjacent_[up].begin(),adjacent_[up].end(),[&](const auto& item){return item.first==other;});
                        if(edge==adjacent_[up].end()) invalid("Root path lost its suppressed edge");
                        orient(other,up,up,edge->second);break;
                    }
                    previous=up;parent=up;up=old_parent;edge_length=old_length;
                }
            }
            candidate_.nodes[root_].children={a_,b};traversal_.touch(root_);
        }
        if(deduplicate_&&!keys_.insert(canonical_newick(candidate_,false)).second) continue;
        traversal_.prepare(candidate_);
        timing_count(TimingCounter::root_candidates);return true;
    }
    traversal_.invalidate();return false;
}
}
