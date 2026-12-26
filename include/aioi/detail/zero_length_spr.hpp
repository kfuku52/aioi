#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {

// Applies to a binary source tree with fixed branch lengths. Missing lengths
// have the usual positive default. The source and compressed alignment must
// remain unchanged for the lifetime of the scan.
class ZeroLengthSpr {
public:
    ZeroLengthSpr(const Tree& tree,const Patterns& patterns):tree_(tree),patterns_(patterns) {}
    bool impossible(SprMove);
    bool same_component(SprMove);

    // Protect every edge incident to either endpoint. In particular this
    // covers the cut stem, both edges fused by suppression and the target
    // before bisection. All screened moves leave every identity intact.
    static std::vector<unsigned char> protected_edges(const Tree& tree) {
        std::vector<unsigned char> mask;
        for(NodeId id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];
            if(!node.parent || node.length!=0.) continue;
            if(mask.empty()) mask.resize(tree.nodes.size());
            for(auto end:{id,*node.parent}) {
                mask[end]=1;
                for(auto child:tree.nodes[end].children) mask[child]=1;
            }
        }
        return mask;
    }

private:
    const Tree& tree_;
    const Patterns& patterns_;
    std::vector<NodeId> top_;
    std::vector<std::uint64_t> masks_;

    bool zero(NodeId id) const {return tree_.nodes[id].length==0.;}
    void prepare_components();
    void prepare_masks();
};
}
