#pragma once
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <numeric>
#include <vector>

namespace aioi::detail {
template<class Score>
bool valid_candidate_score(const Score& score) {
    return !std::isnan(score.objective) && !std::isnan(score.sequence) &&
           !std::isnan(score.reconciliation);
}

template<class Score>
double candidate_component(const Score& score,unsigned criterion) {
    if(criterion==1) return score.sequence;
    if(criterion==2) return score.reconciliation;
    return score.objective;
}

// The worst retained score can only rise. A tie at the final cutoff
// must also lie within the tolerance at the time it enters the stream.
template<class Entry,class Score>
bool near_candidate_prefix(const std::vector<Entry>& heap,const Score& score,unsigned criterion,
                           std::size_t count,double tolerance) {
    return count && (heap.size()<count ||
        candidate_component(score,criterion)>=candidate_component(heap.front().score,criterion)-tolerance);
}

// Match the successive stable objective/sequence/reconciliation sorts exactly
// for non-NaN scores. Earlier rankings become tie breakers of later rankings.
// Candidate indices provide the final stable tie break, including signed zero.
template<class Score>
bool candidate_score_precedes(const Score& x,std::size_t a,const Score& y,std::size_t b,unsigned criterion) {
    if(criterion==2 && x.reconciliation!=y.reconciliation)
        return x.reconciliation>y.reconciliation;
    if(criterion>=1 && x.sequence!=y.sequence) return x.sequence>y.sequence;
    if(x.objective!=y.objective) return x.objective>y.objective;
    return a<b;
}

template<class Candidates>
void candidate_score_prefix(std::vector<std::size_t>& indices,const Candidates& candidates,
                            unsigned criterion,std::size_t count) {
    // Validate every call, including an empty requested prefix. Arbitrary
    // backend callbacks must not put a NaN into an ordering comparator.
    for(const auto& candidate:candidates)
        if(!valid_candidate_score(candidate.score))
            throw Error(ExitCode::numerical,"NaN candidate score in topology selection");

    if(!count) return;
    std::iota(indices.begin(),indices.end(),std::size_t{0});
    auto before=[&](std::size_t a,std::size_t b) {
        return candidate_score_precedes(candidates[a].score,a,candidates[b].score,b,criterion);
    };
    count=std::min(count,indices.size());
    if(count==indices.size()) std::sort(indices.begin(),indices.end(),before);
    else std::partial_sort(indices.begin(),indices.begin()+count,indices.end(),before);
}

// Maintain the best count entries with the weakest retained entry at the root.
template<class Entry>
void keep_candidate_score_prefix(std::vector<Entry>& heap,const Entry& entry,unsigned criterion,std::size_t count) {
    if(!count) return;
    auto before=[criterion](const Entry& a,const Entry& b) {
        return candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,criterion);
    };
    if(heap.size()<count) {
        heap.push_back(entry);
        std::push_heap(heap.begin(),heap.end(),before);
    } else if(before(entry,heap.front())) {
        std::pop_heap(heap.begin(),heap.end(),before);
        heap.back()=entry;
        std::push_heap(heap.begin(),heap.end(),before);
    }
}
}
