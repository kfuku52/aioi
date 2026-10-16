#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <limits>
#include <queue>

namespace aioi {
void apply_spr(Tree& tree,SprMove move) {
    const auto u=move.prune,w=move.target;
    if(u>=tree.nodes.size()||w>=tree.nodes.size()||u==tree.root||!tree.nodes[u].parent) invalid("Invalid SPR move");
    const auto p=*tree.nodes[u].parent;
    if(p==tree.root||tree.nodes[p].children.size()!=2||!tree.nodes[p].parent) invalid("Invalid SPR prune parent");
    const auto g=*tree.nodes[p].parent,v=tree.nodes[p].children[tree.nodes[p].children[0]==u?1:0];
    if(w==tree.root||w==p) invalid("Invalid SPR target");
    for(auto id=w;;) {if(id==u) invalid("SPR target belongs to the pruned subtree");if(!tree.nodes[id].parent) break;id=*tree.nodes[id].parent;}
    for(auto& child:tree.nodes[g].children) if(child==p) child=v;
    tree.nodes[v].parent=g;tree.nodes[v].length=tree.nodes[v].length.value_or(.1)+tree.nodes[p].length.value_or(.1);
    const auto parent=*tree.nodes[w].parent;
    for(auto& child:tree.nodes[parent].children) if(child==w) child=p;
    const double length=tree.nodes[w].length.value_or(.1);
    tree.nodes[p].parent=parent;tree.nodes[p].length=length*.5;tree.nodes[p].children={u,w};
    tree.nodes[u].parent=p;tree.nodes[w].parent=p;tree.nodes[w].length=length*.5;
}
std::size_t SprCandidates::ShapeHash::operator()(const ShapeKey& key) const noexcept {
    std::size_t hash=0;
    for(auto value:key) hash^=std::hash<std::uint64_t>{}(value)+0x9e3779b97f4a7c15ULL+(hash<<6)+(hash>>2);
    return hash;
}
SprCandidates::SprCandidates(const Tree& tree,std::size_t radius):source_(tree),candidate_(tree),
    order_(postorder(tree)),pruned_(tree.nodes.size()),distance_(tree.nodes.size()),
    dependencies_(tree.nodes.size()),tokens_(tree.nodes.size()),leaves_(tree.nodes.size()),radius_(radius) {
    TimingScope timing(TimingPhase::spr_generation);
    std::unordered_map<std::string,std::uint64_t> labels;
    for(auto id:order_) if(tree.nodes[id].leaf()) {
        const auto [entry,inserted]=labels.emplace(tree.nodes[id].label,next_token_);
        if(inserted) ++next_token_;
        leaves_[id]=entry->second;
    }
    visited_.insert(shape());
}
std::uint64_t SprCandidates::shape() {
    // After initial interning, only edited nodes and their current ancestors
    // can have different shapes. The frontier follows exact postorder, so new
    // intern tokens and visited-candidate ordering stay identical.
    std::vector<NodeId> initial;
    std::span<const NodeId> order;
    if(!tokens_[candidate_.root]) {initial=postorder(candidate_);order=initial;}
    else {traversal_.prepare(candidate_);order=traversal_.changed_;}
    for(auto id:order) {
        const auto& node=candidate_.nodes[id];
        if(node.leaf()) {tokens_[id]=leaves_[id];continue;}
        if(node.children.size()>3) unsupported("SPR canonical topology requires binary tree or degree-three root");
        ShapeKey key{};
        for(std::size_t i=0;i<node.children.size();++i) key[i]=tokens_[node.children[i]];
        std::sort(key.begin(),key.end());
        if(tokens_[id]&&dependencies_[id]==key) continue;
        if(next_token_==std::numeric_limits<std::uint64_t>::max()) throw Error(ExitCode::resource,"SPR topology token space exhausted");
        const auto [entry,inserted]=shapes_.emplace(key,next_token_);
        if(inserted) ++next_token_;
        tokens_[id]=entry->second;dependencies_[id]=key;
    }
    return tokens_[candidate_.root];
}
void SprCandidates::rollback() {
    for(auto& [id,node]:undo_) {traversal_.touch(id);candidate_.nodes[id]=std::move(node);}
    undo_.clear();
}
bool SprCandidates::next() {
    TimingScope timing(TimingPhase::spr_generation);
    traversal_.begin();
    while(cut_<order_.size()) {
        rollback();const auto u=order_[cut_];
        if(u==source_.root||*source_.nodes[u].parent==source_.root) {++cut_;ready_=false;continue;}
        const auto p=*source_.nodes[u].parent,g=*source_.nodes[p].parent;
        const auto v=source_.nodes[p].children[source_.nodes[p].children[0]==u?1:0];
        if(!ready_) {
            std::fill(pruned_.begin(),pruned_.end(),false);std::vector<NodeId> stack{u};
            while(!stack.empty()) {const auto id=stack.back();stack.pop_back();pruned_[id]=true;for(auto child:source_.nodes[id].children) stack.push_back(child);}
            std::fill(distance_.begin(),distance_.end(),source_.nodes.size());distance_[p]=0;
            std::queue<NodeId> pending;pending.push(p);
            while(!pending.empty()) {
                const auto id=pending.front();pending.pop();
                if(radius_&&distance_[id]>=radius_) continue;
                auto adjacent=source_.nodes[id].children;if(source_.nodes[id].parent) adjacent.push_back(*source_.nodes[id].parent);
                for(auto neighbor:adjacent) if(distance_[neighbor]==source_.nodes.size()) {distance_[neighbor]=distance_[id]+1;pending.push(neighbor);}
            }
            target_=0;ready_=true;
        }
        while(target_<order_.size()) {
            rollback();const auto w=order_[target_++];
            if(w==source_.root||w==p||pruned_[w]||(radius_&&distance_[w]>radius_)) continue;
            const auto parent=w==v?g:*source_.nodes[w].parent;
            for(auto id:{u,p,g,v,w,parent}) if(std::none_of(undo_.begin(),undo_.end(),[&](const auto& item){return item.first==id;})) {undo_.emplace_back(id,candidate_.nodes[id]);traversal_.touch(id);}
            move_={u,w};apply_spr(candidate_,move_);
            if(!visited_.insert(shape()).second) continue;
            timing_count(TimingCounter::spr_candidates);return true;
        }
        ++cut_;ready_=false;
    }
    rollback();traversal_.invalidate();return false;
}
}
