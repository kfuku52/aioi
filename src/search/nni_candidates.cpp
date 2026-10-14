#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"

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
NniCandidates::NniCandidates(const Tree& tree):source_(tree),candidate_(tree),order_(postorder(tree)) {
    TimingScope timing(TimingPhase::nni_generation);
    std::set<std::string> labels;
    for(auto id:order_) if(tree.nodes[id].leaf()&&!labels.insert(tree.nodes[id].label).second) deduplicate_=true;
}
bool NniCandidates::next() {
    TimingScope timing(TimingPhase::nni_generation);
    while(index_<order_.size()) {
        if(active_) {apply_nni(candidate_,move_);active_=false;}
        const auto id=order_[index_];const auto& node=source_.nodes[id];
        if(node.leaf()||!node.parent) {++index_;which_=0;continue;}
        move_={id,which_++};if(which_==2) {++index_;which_=0;}
        apply_nni(candidate_,move_);active_=true;
        if(deduplicate_&&!keys_.insert(canonical_newick(candidate_,false)).second) continue;
        timing_count(TimingCounter::nni_candidates);return true;
    }
    if(active_) {apply_nni(candidate_,move_);active_=false;}
    return false;
}
}
