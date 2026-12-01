#pragma once
#include "aioi/likelihood.hpp"

namespace aioi::detail {
// Four-category DNA or protein reversible scoring on a fixed binary source tree.
// Moves keep the cut stem and bisect the target edge. A new pass is required
// after changing the source lengths or the substitution model.
class SprSequenceLikelihood {
public:
    SprSequenceLikelihood(const Tree&,const Patterns&,const Substitution&);
    ~SprSequenceLikelihood();
    SprSequenceLikelihood(const SprSequenceLikelihood&)=delete;
    SprSequenceLikelihood& operator=(const SprSequenceLikelihood&)=delete;
    // Empty if the search clock expires while preparing a block of placements.
    std::optional<double> score(NodeId cut,NodeId target);
private:
    struct Impl;
    template<unsigned States> struct Workspace;
    std::unique_ptr<Impl> impl_;
};
}
