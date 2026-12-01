#pragma once
#include "aioi/likelihood.hpp"
#include <limits>

namespace aioi::detail {
// Indexed by the internal child and the index of its exchanged grandchild.
// Requires a fixed binary tree and a four-category reversible substitution.
std::optional<std::vector<std::array<double,2>>> nni_sequence_likelihoods(
    const Tree&,const Patterns&,const Substitution&);

// Four-category reversible graft scores from a fixed binary source tree.
// Moves keep the cut stem and bisect the target edge. All three constructor
// arguments must outlive this workspace and retain their original values.
class SprSequenceLikelihood {
public:
    SprSequenceLikelihood(const Tree&,const Patterns&,const Substitution&,std::size_t radius=0,unsigned workers=1);
    ~SprSequenceLikelihood();
    unsigned workers_used() const noexcept;
    SprSequenceLikelihood(const SprSequenceLikelihood&)=delete;
    SprSequenceLikelihood& operator=(const SprSequenceLikelihood&)=delete;
    // Supply a legal move from SprCandidates on the source tree and radius.
    // Empty if the search clock expires while preparing a block of placements.
    std::optional<double> score(NodeId cut,NodeId target,
        std::size_t remaining=std::numeric_limits<std::size_t>::max());
private:
    struct Impl;
    template<unsigned States> struct Workspace;
    std::unique_ptr<Impl> impl_;
};
}
