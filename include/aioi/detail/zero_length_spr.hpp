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
