// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include "beagle_scale_policy.hpp"
#include <arm_neon.h>
#include <cstddef>
#include <cmath>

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

// A compact tip selects one matrix entry per pattern. The other child
// uses the same ordered even/odd projection as the two-partial kernel.
template<int Sites>
inline void protein_state_tile(double* dest, const int* states, const double* partials,
                               const double* tip_matrix, const double* partial_matrix) {
    for (int parent = 0; parent < 20; ++parent) {
        const double* row = partial_matrix + parent * 21;
        float64x2_t sums[Sites]{};
        for (int child = 0; child < 20; child += 2) {
            const auto coefficient = vld1q_f64(row + child);
            for (int k = 0; k < Sites; ++k)
                sums[k] += coefficient * vld1q_f64(partials + k * 20 + child);
        }
        for (int k = 0; k < Sites; ++k)
            dest[k * 20 + parent] = tip_matrix[parent * 21 + states[k]] * vaddvq_f64(sums[k]);
    }
}

inline bool protein_states(double* dest, const int* states, const double* partials,
                           const double* tip_matrix, const double* partial_matrix, int patterns) {
    int site = 0;
    for (; patterns - site >= 8; site += 8)
        protein_state_tile<8>(dest + site * 20, states + site, partials + site * 20, tip_matrix, partial_matrix);
    for (; site < patterns; ++site)
        protein_state_tile<1>(dest + site * 20, states + site, partials + site * 20, tip_matrix, partial_matrix);
    return true;
}

inline bool protein_states(float*, const int*, const float*, const float*, const float*, int) {
    return false;
}

template<int States>
inline bool scale_four_categories(double* partials, double* scales, double* cumulative,
                                  int patterns, int padded_patterns) {
    const auto stride = static_cast<std::size_t>(padded_patterns) * States;
    for (int site = 0; site < patterns; ++site) {
        double* first = partials + static_cast<std::size_t>(site) * States;
        auto maxima = vdupq_n_f64(0);
        for (int category = 0; category < 4; ++category) {
            const double* row = first + category * stride;
            for (int state = 0; state < States; state += 2)
                maxima = vmaxnmq_f64(maxima, vld1q_f64(row + state));
        }
        double maximum = vmaxnmvq_f64(maxima);
        if (maximum == 0) maximum = 1;
        double log_maximum = 0;
        if (maximum != 1) {
            const bool divide=scale_requires_division(maximum);
            const auto scale=vdupq_n_f64(divide?maximum:1./maximum);
            for (int category = 0; category < 4; ++category) {
                double* row = first + category * stride;
                for (int state = 0; state < States; state += 2) {
                    const auto values=vld1q_f64(row+state);
                    vst1q_f64(row+state,divide?vdivq_f64(values,scale):vmulq_f64(values,scale));
                }
            }
            log_maximum = std::log(maximum);
        }
        scales[site] = log_maximum;
        if (cumulative) cumulative[site] += log_maximum;
    }
    return true;
}

template<int States>
inline bool scale_four_categories(float*, float*, float*, int, int) {
    return false;
}
}
