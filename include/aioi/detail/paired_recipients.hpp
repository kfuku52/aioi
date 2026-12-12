#pragma once
#include "aioi/tree.hpp"
#include <array>

namespace aioi::detail {
struct RecipientFork {NodeId id,left,right;};
struct PairedRecipientStatistics {std::size_t positive_calls=0,positive_rows=0,explicit_terms=0;};
// Borrow an immutable, connected binary species layout. The backend retains
// its Context for longer than this workspace. Each lane follows the original
// scalar operation order; adjacent lanes allow SIMD without a cross-lane sum.
class PairedRecipients {
public:
    PairedRecipients(const std::vector<RecipientFork>&,const std::vector<std::size_t>&,NodeId);
    PairedRecipientStatistics means(const std::vector<double>&,const std::vector<double>&,
                                    std::vector<double>&,std::vector<double>&) const;
    bool try_certified_single_projection(const std::vector<double>&,std::vector<double>&,PairedRecipientStatistics&) const;
    std::size_t working_memory_bytes() const;
private:
    using Pair=std::array<long double,2>;
    template<std::size_t Lanes>
    bool certified_means(const std::array<const std::vector<double>*,Lanes>&,
                         const std::array<std::vector<double>*,Lanes>&,PairedRecipientStatistics&) const;
    const std::vector<RecipientFork>& forks_;
    const std::vector<std::size_t>& counts_;
    NodeId root_;
    std::vector<bool> internal_;
    mutable std::vector<Pair> subtree_,ancestors_,incomparable_;
    mutable std::array<std::vector<NodeId>,2> exceptions_;
};
}
