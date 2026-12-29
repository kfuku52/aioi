#pragma once
#include "aioi/search.hpp"
#include <optional>

namespace aioi::detail {
// One analysis can rebuild its estimator for several DTLX starts. Share the
// one-shot trial across those starts, independently of the ordinary scale step.
struct FreeRateRestart {
    bool attempted=false, evaluated=false, accepted=false;
    bool just_reanchored=false;

    // Only the fixed-eta primary fit can supply a verification alignment.
    // Count these comparisons separately from the one-shot split.
    const Alignment* plateau_data=nullptr;
    std::size_t pairs=0,checks=0,jumps=0;
    double gain=0,seconds=0;
};

// Given the sorted, unit-mean R4 likelihood model, replace only the optimizer
// ratios on success and return the matching length factor.
std::optional<double> split_free_rate(const Tree&,const Patterns&,const Substitution&,
                                      SubstitutionParameters&);

// The estimator anchors the last rate, weight and exchangeability at one.
// Keep its parameter state synchronized with the accepted sequence kernel.
struct FreeRateLine {
    const Model& model;
    SubstitutionParameters& parameters;
    FreeRateRestart* restart=nullptr;

    using Evaluate=std::function<bool(const Tree&,JointScore&)>;
    using Accepted=std::function<void()>;
    bool scale(SequenceLikelihood&,SearchResult&,const Evaluate&,const Accepted&) const;
    bool project(SequenceLikelihood&,const Substitution& live,SearchResult&,const Tree& previous_tree,
                 const SubstitutionParameters& previous,double sequence_gain,std::size_t limit,
                 const std::function<void(const char*)>& trace) const;
    bool extend(SequenceLikelihood&,SearchResult&,const SubstitutionParameters& previous,
                std::span<const double> previous_lengths,const Evaluate&,const Accepted&) const;
private:
    enum class Step { interrupted, rejected, accepted };
    bool split(SequenceLikelihood&,SearchResult&,const Evaluate&,const Accepted&) const;
    Step try_step(SequenceLikelihood&,SearchResult&,SubstitutionParameters&&,Tree&&,
                  std::size_t changes,const Evaluate&,const Accepted&) const;
};
}
