#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>

namespace aioi {
void apply_nni(Tree& tree,NniMove move) {
    auto& node=tree.nodes.at(move.child);
    if(node.leaf()||!node.parent||move.which>1) invalid("Invalid NNI move");
    const auto parent=*node.parent;
    if(node.children.size()!=2||tree.nodes[parent].children.size()!=2) unsupported("NNI requires a rooted binary tree");
    const auto sibling=tree.nodes[parent].children[tree.nodes[parent].children[0]==move.child?1:0];
    const auto exchanged=node.children[move.which];node.children[move.which]=sibling;
    for(auto& c:tree.nodes[parent].children) if(c==sibling) c=exchanged;
    tree.nodes[sibling].parent=move.child;tree.nodes[exchanged].parent=parent;
}
NniCandidates::NniCandidates(const Tree& tree):candidate_(tree),order_(postorder(tree)) {
    TimingScope timing(TimingPhase::nni_generation);
    std::set<std::string> labels;
    for(auto id:order_) if(tree.nodes[id].leaf()&&!labels.insert(tree.nodes[id].label).second) deduplicate_=true;
}
std::optional<std::size_t> NniCandidates::size() const {
    if(deduplicate_) return std::nullopt;
    return 2*static_cast<std::size_t>(std::count_if(order_.begin(),order_.end(),[this](NodeId id) {
        const auto& node=candidate_.nodes[id];
        return !node.leaf()&&id!=candidate_.root;
    }));
}
bool NniCandidates::next() {
    TimingScope timing(TimingPhase::nni_generation);
    traversal_.begin();
    auto edit=[&] {traversal_.touch(move_.child);traversal_.touch(*candidate_.nodes[move_.child].parent);apply_nni(candidate_,move_);};
    while(index_<order_.size()) {
        if(active_) {edit();active_=false;}
        const auto id=order_[index_];const auto& node=candidate_.nodes[id];
        if(node.leaf()||!node.parent) {++index_;which_=0;continue;}
        move_={id,which_++};if(which_==2) {++index_;which_=0;}
        edit();active_=true;
        if(deduplicate_&&!keys_.insert(canonical_newick(candidate_,false)).second) continue;
        traversal_.prepare_nni(candidate_,{move_.child,*candidate_.nodes[move_.child].parent});
        timing_count(TimingCounter::nni_candidates);return true;
    }
    if(active_) {edit();active_=false;}
    traversal_.invalidate();
    return false;
}
}
