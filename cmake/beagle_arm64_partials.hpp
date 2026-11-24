// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include <arm_neon.h>
#include <cstddef>

namespace aioi_beagle {

// One lane accumulates the even terms, the other the odd terms. These are
// the two independent sums used by the pinned generic BEAGLE kernel.
template<int Sites>
inline void protein_partial_tile(double* dest, const double* left, const double* right,
                                 const double* lm, const double* rm) {
    for (int parent = 0; parent < 20; ++parent) {
        const double* lrow = lm + parent * 21;
        const double* rrow = rm + parent * 21;
        float64x2_t ls[Sites]{}, rs[Sites]{};
        for (int child = 0; child < 20; child += 2) {
            const auto a = vld1q_f64(lrow + child);
            const auto b = vld1q_f64(rrow + child);
            for (int k = 0; k < Sites; ++k) {
                ls[k] += a * vld1q_f64(left + k * 20 + child);
                rs[k] += b * vld1q_f64(right + k * 20 + child);
            }
        }
        for (int k = 0; k < Sites; ++k)
            dest[k * 20 + parent] = vaddvq_f64(ls[k]) * vaddvq_f64(rs[k]);
    }
}

inline bool protein_partials(double* dest, const double* left, const double* right,
                             const double* lm, const double* rm, int patterns) {
    // Share the same matrix loads across eight independent site patterns.
    std::size_t offset = 0;
    for (; patterns >= 8; patterns -= 8, offset += 8 * 20)
        protein_partial_tile<8>(dest + offset, left + offset, right + offset, lm, rm);
    for (; patterns > 0; --patterns, offset += 20)
        protein_partial_tile<1>(dest + offset, left + offset, right + offset, lm, rm);
    return true;
}

// BEAGLE instantiates the same generic class for single precision.
inline bool protein_partials(float*, const float*, const float*, const float*, const float*, int) {
    return false;
}
}
