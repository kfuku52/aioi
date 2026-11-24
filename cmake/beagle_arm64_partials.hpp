// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include <arm_neon.h>

namespace aioi_beagle {

// One lane accumulates the even terms, the other the odd terms. These are
// the two independent sums used by the pinned generic BEAGLE kernel.
inline bool protein_partials(double* dest, const double* left, const double* right,
                             const double* lm, const double* rm, int patterns) {
    for (int site = 0; site < patterns; ++site) {
        for (int parent = 0; parent < 20; ++parent) {
            const double* lrow = lm + parent * 21;
            const double* rrow = rm + parent * 21;
            float64x2_t ls = vdupq_n_f64(0), rs = vdupq_n_f64(0);
            for (int child = 0; child < 20; child += 2) {
                ls += vld1q_f64(lrow + child) * vld1q_f64(left + child);
                rs += vld1q_f64(rrow + child) * vld1q_f64(right + child);
            }
            dest[parent] = vaddvq_f64(ls) * vaddvq_f64(rs);
        }
        dest += 20;
        left += 20;
        right += 20;
    }
    return true;
}

// BEAGLE instantiates the same generic class for single precision.
inline bool protein_partials(float*, const float*, const float*, const float*, const float*, int) {
    return false;
}
}
