#pragma once
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <numeric>
#include <vector>

namespace aioi::detail {
// Match the successive stable objective/sequence/reconciliation sorts exactly
// for non-NaN scores. Earlier rankings become tie breakers of later rankings.
// Candidate indices provide the final stable tie break, including signed zero.
template<class Candidates>
void candidate_score_prefix(std::vector<std::size_t>& indices,const Candidates& candidates,
                            unsigned criterion,std::size_t count) {
    // Validate every call, including an empty requested prefix. Arbitrary
    // backend callbacks must not put a NaN into an ordering comparator.
    for(const auto& candidate:candidates) {
        const auto& score=candidate.score;
        if(std::isnan(score.objective)||std::isnan(score.sequence)||std::isnan(score.reconciliation))
            throw Error(ExitCode::numerical,"NaN candidate score in topology selection");
    }
    if(!count) return;
    std::iota(indices.begin(),indices.end(),std::size_t{0});
    auto before=[&](std::size_t a,std::size_t b) {
        const auto& x=candidates[a].score;const auto& y=candidates[b].score;
        if(criterion==2) {
            if(x.reconciliation>y.reconciliation) return true;
            if(y.reconciliation>x.reconciliation) return false;
        }
        if(criterion>=1) {
            if(x.sequence>y.sequence) return true;
            if(y.sequence>x.sequence) return false;
        }
        if(x.objective>y.objective) return true;
        if(y.objective>x.objective) return false;
        return a<b;
    };
    count=std::min(count,indices.size());
    if(count==indices.size()) std::sort(indices.begin(),indices.end(),before);
    else std::partial_sort(indices.begin(),indices.begin()+count,indices.end(),before);
}
}
