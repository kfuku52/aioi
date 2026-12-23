#include "aioi/detail/x1_profile.hpp"
#include "aioi/error.hpp"
#include "aioi/optimize.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <map>
#include <utility>

namespace aioi::detail {
namespace {
constexpr double neg=-std::numeric_limits<double>::infinity();
constexpr double flat_tolerance=1e-8;
constexpr std::array grid{0.,.25,.5,.75,1.};
struct Peak {
    double x=0, value=neg;
    bool flat=false;
};

// Preserve the incumbent even on a non-unimodal slice. A flat slice
// has no estimated location. A wholly infeasible slice has no peak.
template<class F>
Peak profile(F score,double seed) {
    Peak best{seed,score(seed)};
    double low=best.value;
    for(double x:grid) {
        const double y=score(x);
        low=std::min(low,y);
        if(y>best.value) best={x,y};
    }
    if(best.value==neg) return best;
    if(best.value-low>flat_tolerance) {
        auto fit=maximize_bounded(0,1,best.x,best.value,
            [&](double x,double& y){ y=score(x);return true; },1e-5,24);
        best={fit.x,fit.value};
    }
    best.flat=best.value-low<=flat_tolerance;
    return best;
}
Json finite_value(double x) { return std::isfinite(x) ? Json(x) : Json(); }
Json location(const Peak& p) { return p.flat || p.value==neg ? Json() : Json(p.x); }
}

Json profile_x1_scopes(const UndatedDtl& backend,const Tree& gene,double fitted_eta,double fitted_log_likelihood) {
    std::map<std::pair<double,double>,double> scores;
    auto score=[&](double within,double mixed) {
        auto [it,fresh]=scores.try_emplace({within,mixed});
        if(fresh) {
            const auto v=backend.evaluate_x1_scopes(gene,within,mixed).log_likelihood;
            if(!std::isfinite(v) && v!=neg) throw Error(ExitCode::numerical,"Invalid X1 scope score");
            it->second=v;
        }
        return it->second;
    };
    const double diagonal=score(fitted_eta,fitted_eta);
    if(!std::isfinite(diagonal) || std::abs(diagonal-fitted_log_likelihood)>1e-7)
        throw Error(ExitCode::numerical,"X1 scope profile disagrees with the shared-rate score");
    const auto shared=profile([&](double x){return score(x,x);},fitted_eta);
    const auto within_only=profile([&](double x){return score(x,0);},shared.x);
    const auto mixed_only=profile([&](double y){return score(0,y);},shared.x);
    double w=shared.x,m=shared.x,best=shared.value;
    auto keep=[&](double x,double y) {
        const auto v=score(x,y);
        if(v>best) { w=x;m=y;best=v; }
    };
    keep(within_only.x,0);
    keep(0,mixed_only.x);
    for(double x:grid) for(double y:grid) keep(x,y);
    for(unsigned pass=0;pass<8;++pass) {
        const double start=best;
        const auto wp=profile([&](double x){return score(x,m);},w);
        keep(wp.x,m);
        const auto mp=profile([&](double y){return score(w,y);},m);
        keep(w,mp.x);
        if(best-start<=flat_tolerance) break;
    }
    // A coordinate absent at the fitted point (or flat on this grid)
    // must not be presented as an estimated zero or an endpoint.
    auto flat=[&](bool within) {
        return std::all_of(grid.begin(),grid.end(),[&](double x){
            return std::abs(best-(within?score(x,m):score(w,x)))<=flat_tolerance;
        });
    };
    const bool fw=flat(true),fm=flat(false);
    return Json::Object{
        {"status",std::string("ok")},{"conditioning",std::string("fixed_returned_rooted_tree_and_dtl")},
        {"affects_primary_fit",false},{"global_optimum_certified",false},
        {"log_no_x",finite_value(score(0,0))},{"eta_shared",location(shared)},
        {"log_shared",shared.value},{"log_within_only",finite_value(within_only.value)},
        {"log_mixed_only",finite_value(mixed_only.value)},
        {"eta_within",fw ? Json() : Json(w)},{"eta_mixed",fm ? Json() : Json(m)},
        {"log_split",best},{"gain_over_shared",best-shared.value},
        {"gain_over_within_only",finite_value(best-within_only.value)},
        {"evaluations",double(scores.size())}};
}
} // namespace aioi::detail
