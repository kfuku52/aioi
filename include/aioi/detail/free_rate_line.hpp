#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {
// The estimator anchors the last rate, weight and exchangeability at one.
// Keep its parameter state synchronized with the accepted sequence kernel.
struct FreeRateLine {
    const Model& model;
    SubstitutionParameters& parameters;

    bool extend(SequenceLikelihood&,SearchResult&,const SubstitutionParameters& previous,
                std::span<const double> previous_lengths,
                const std::function<bool(const Tree&,JointScore&)>& evaluate,
                const std::function<void()>& accepted) const;
};
}
