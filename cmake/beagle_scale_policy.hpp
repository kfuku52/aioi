// Copyright (c) 2026 aioi contributors. MIT license.
#ifndef AIOI_BEAGLE_SCALE_POLICY_HPP
#define AIOI_BEAGLE_SCALE_POLICY_HPP
#include <limits>

namespace aioi_beagle {
template<class Real>
constexpr bool scale_requires_division(Real maximum) noexcept {
    // The ratio of two finite partials is bounded by one, even when the
    // reciprocal of the nonzero maximum is outside the representable range.
    return maximum<=Real{1}/std::numeric_limits<Real>::max();
}
}
#endif
