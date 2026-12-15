#pragma once
#include <cmath>

namespace aioi::detail {
// A heuristic for the optional positive-eta start only. A material gain
// resets the count. A local round alone must never end the search.
class PositiveRestart {
    unsigned small_rounds_=0;
public:
    bool release(double gap,double gain,double threshold,bool unrestricted) {
        if(!(threshold>0) || !std::isfinite(gain) || gain>=threshold) {
            small_rounds_=0;
            return false;
        }
        ++small_rounds_;
        return unrestricted && small_rounds_>=3 && std::isfinite(gap) && gap>4*threshold;
    }
};
}
