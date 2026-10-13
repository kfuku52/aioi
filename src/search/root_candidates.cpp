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
bool RootCandidates::next() {
    TimingScope timing(TimingPhase::root_generation);
    if(singleton_) {singleton_=false;timing_count(TimingCounter::root_candidates);return true;}
    while(a_<adjacent_.size()) {
        if(edge_==adjacent_[a_].size()) {++a_;edge_=0;continue;}
        const auto [b,length]=adjacent_[a_][edge_++];
        if(a_>=b) continue;
        for(auto& node:candidate_.nodes) {node.children.clear();node.parent.reset();node.length.reset();}
        candidate_.nodes[root_].label.clear();candidate_.nodes[root_].children={a_,b};
        pending_.clear();pending_.push_back({b,a_,root_,length*.5});pending_.push_back({a_,b,root_,length*.5});
        while(!pending_.empty()) {
            const auto p=pending_.back();pending_.pop_back();auto& node=candidate_.nodes[p.id];
            node.parent=p.parent;node.length=p.length;
            for(const auto& [next,d]:adjacent_[p.id]) if(next!=p.previous) node.children.push_back(next);
            // Stack orientation has the same traversal and ordered children as
            // the legacy recursive construction, including the suppressed root.
            for(auto i=adjacent_[p.id].rbegin();i!=adjacent_[p.id].rend();++i)
                if(i->first!=p.previous) pending_.push_back({i->first,p.id,p.id,i->second});
        }
        if(deduplicate_&&!keys_.insert(canonical_newick(candidate_,false)).second) continue;
        timing_count(TimingCounter::root_candidates);return true;
    }
    return false;
}
}
