#pragma once
#include "aioi/tree.hpp"

namespace aioi::detail {
// Reference-only operator: incomparable branches are the disjoint sibling
// subtrees along a donor's ancestor path. No total-minus-path subtraction,
// optimized plan, optimized numeric state, or inside cache is used.
class PositiveRecipients {
public:
    explicit PositiveRecipients(const Tree&);
    void means(const std::vector<double>& values,std::vector<double>& output) const;
    const std::vector<std::size_t>& counts() const {return counts_;}
    std::size_t working_memory_bytes() const;
private:
    struct Fork {NodeId id,left,right;};
    std::size_t size_;NodeId root_;
    std::vector<Fork> forks_;
    std::vector<std::size_t> counts_;
    mutable std::vector<long double> subtree_,incomparable_;
};
}
