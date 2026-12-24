#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {
// The estimator anchors the last rate, weight and exchangeability at one.
// Keep its parameter state synchronized with the accepted sequence kernel.
struct FreeRateLine {
    const Model& model;
    SubstitutionParameters& parameters;

    using Evaluate=std::function<bool(const Tree&,JointScore&)>;
    using Accepted=std::function<void()>;
    bool scale(SequenceLikelihood&,SearchResult&,const Evaluate&,const Accepted&) const;
    bool extend(SequenceLikelihood&,SearchResult&,const SubstitutionParameters& previous,
                std::span<const double> previous_lengths,const Evaluate&,const Accepted&) const;
private:
    enum class Step { interrupted, rejected, accepted };
    Step try_step(SequenceLikelihood&,SearchResult&,SubstitutionParameters&&,Tree&&,
                  std::size_t changes,const Evaluate&,const Accepted&) const;
};
}
