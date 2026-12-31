// Copyright (c) 2026 aioi contributors. MIT license.
#ifndef AIOI_BEAGLE_SCALE_POLICY_HPP
#define AIOI_BEAGLE_SCALE_POLICY_HPP
#include <limits>

namespace aioi_beagle {
// Each manual CPU scale buffer has its own allocation. Stream four sources
// per destination load, retaining the supplied addition order at every site.
// Leave single sources and blocks reading their own running sum to BEAGLE.
template<class Real>
inline int accumulate_log_groups(Real* const* buffers, const int* ids, int count,
                                 int destination, int patterns) {
    Real* sum = buffers[destination];
    int i = 0;
    for (; count - i >= 4; i += 4) {
        const Real* a = buffers[ids[i]];
        const Real* b = buffers[ids[i + 1]];
        const Real* c = buffers[ids[i + 2]];
        const Real* d = buffers[ids[i + 3]];
        if (a == sum || b == sum || c == sum || d == sum) return i;
        for (int j = 0; j < patterns; ++j)
            sum[j] = sum[j] + a[j] + b[j] + c[j] + d[j];
    }
    // Cached subtree totals often add exactly two children.
    if (count - i >= 2) {
        const Real* a = buffers[ids[i]];
        const Real* b = buffers[ids[i + 1]];
        if (a == sum || b == sum) return i;
        for (int j = 0; j < patterns; ++j)
            sum[j] = sum[j] + a[j] + b[j];
        i += 2;
    }
    return i;
}

template<class Real>
constexpr bool scale_requires_division(Real maximum) noexcept {
    // The ratio of two finite partials is bounded by one, even when the
    // reciprocal of the nonzero maximum is outside the representable range.
    return maximum<=Real{1}/std::numeric_limits<Real>::max();
}
}
#endif
