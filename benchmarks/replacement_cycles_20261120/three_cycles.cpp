// Research-only mixture. The build script links the published one-cycle kernel
// under a separate symbol, so all branch and root computations stay identical.
#include "aioi/detail/nonreversible_roots.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>

namespace aioi::detail {
EdgeLogLikelihoods single_cycle_roots(const Tree&,const Patterns&,const Substitution&,double);

EdgeLogLikelihoods circulation_roots(const Tree& tree,const Patterns& patterns,
                                    const Substitution& model,double reversible) {
    auto result=single_cycle_roots(tree,patterns,model,reversible);
    constexpr std::array<std::array<unsigned,4>,2> alternatives{{{0,1,3,2},{0,2,1,3}}};
    for (const auto& order:alternatives) {
        auto permuted_model=model;
        std::array<unsigned,16> masks{};
        for (unsigned i=0;i<4;++i) {
            permuted_model.frequencies[i]=model.frequencies[order[i]];
            for (unsigned j=0;j<4;++j) permuted_model.q[4*i+j]=model.q[4*order[i]+order[j]];
            for (unsigned m=0;m<16;++m) masks[m]|=((m>>order[i])&1U)<<i;
        }
        auto permuted=patterns;
        for (auto& pattern:permuted.masks)
            for (auto& m:pattern) m=masks.at(m);
        auto scores=single_cycle_roots(tree,permuted,permuted_model,reversible);
        for (auto& [edge,ll]:result) {
            const double b=scores.at(edge);
            if (std::isinf(ll) && ll<0) ll=b;
            else if (std::isfinite(b)) ll=std::max(ll,b)+std::log1p(std::exp(-std::abs(ll-b)));
        }
    }
    for (auto& [edge,ll]:result) ll-=std::log(3.);
    return result;
}
}
