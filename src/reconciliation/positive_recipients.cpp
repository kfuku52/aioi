#include "aioi/detail/positive_recipients.hpp"
#include "aioi/error.hpp"
#include <algorithm>

namespace aioi::detail {
PositiveRecipients::PositiveRecipients(const Tree& tree):size_(tree.nodes.size()),root_(tree.root),counts_(size_,0) {
    // Build an independent traversal directly from the species tree, rather
    // than borrowing the optimized Context's postorder/forks/recipient counts.
    std::vector<NodeId> stack{root_},preorder;
    while(!stack.empty()) {
        const auto id=stack.back();stack.pop_back();preorder.push_back(id);
        const auto& c=tree.nodes.at(id).children;
        if(!c.empty()&&c.size()!=2) unsupported("Positive recipient aggregation requires binary species tree");
        for(auto child:c) stack.push_back(child);
    }
    std::vector<std::size_t> subtree_count(size_,1);
    for(auto it=preorder.rbegin();it!=preorder.rend();++it) {
        const auto& c=tree.nodes[*it].children;
        if(c.empty()) continue;
        forks_.push_back({*it,c[0],c[1]});
        subtree_count[*it]+=subtree_count[c[0]];subtree_count[*it]+=subtree_count[c[1]];
    }
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        counts_[it->left]=counts_[it->id]+subtree_count[it->right];
        counts_[it->right]=counts_[it->id]+subtree_count[it->left];
    }
}
void PositiveRecipients::means(const std::vector<double>& values,std::vector<double>& output) const {
    if(values.size()!=size_) throw Error(ExitCode::numerical,"Positive recipient operator size mismatch");
    subtree_.assign(values.begin(),values.end());incomparable_.assign(size_,0);
    for(const auto& f:forks_) {subtree_[f.id]+=subtree_[f.left];subtree_[f.id]+=subtree_[f.right];}
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        incomparable_[it->left]=incomparable_[it->id]+subtree_[it->right];
        incomparable_[it->right]=incomparable_[it->id]+subtree_[it->left];
    }
    output.assign(size_,0);
    for(std::size_t i=0;i<size_;++i) if(counts_[i]) output[i]=static_cast<double>(incomparable_[i]/static_cast<long double>(counts_[i]));
}
std::size_t PositiveRecipients::working_memory_bytes() const {
    return sizeof(*this)+forks_.capacity()*sizeof(Fork)+counts_.capacity()*sizeof(std::size_t)
        +(subtree_.capacity()+incomparable_.capacity())*sizeof(long double);
}
}
