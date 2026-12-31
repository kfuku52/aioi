// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include "beagle_scale_policy.hpp"
#include "beagle_protein_identity.hpp"
#include <arm_neon.h>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>
#include <cmath>

namespace aioi_beagle {

#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__apple_build_version__) && __clang_major__ == 21 && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
// Only the SIMD plugin includes this header with AIOI_BEAGLE_ARM64_PARTIALS.
// Mark this Mach-O slice privately without changing CPU-Double's name or ABI.
__attribute__((used, section("__TEXT,__aioi_neon20"))) static const unsigned char neon20_version = 1;
#endif

inline bool dna_identity_matrix(const double* matrix) {
    static const double identity[4][4] = {{1}, {0,1}, {0,0,1}, {0,0,0,1}};
    for (int i = 0; i < 4; ++i)
        if (std::memcmp(matrix + i * 5, identity[i], sizeof identity[i])) return false;
    return true;
}

// High words below 0x7ff00000 exclude -0, negatives, Inf and NaNs.
inline uint32x4_t dna_high_words(float64x2_t x, float64x2_t y) {
    return vshrn_high_n_u64(vshrn_n_u64(vreinterpretq_u64_f64(x), 32),
                             vreinterpretq_u64_f64(y), 32);
}

// CPU4 uses four rows of five entries. Column four is padding for
// partials. A zero edge can be on either side of the update.
__attribute__((noinline)) inline bool dna_identity_pair(double* dest,const double* a,const double* left,
                              const double* b,const double* right,int patterns) {
    if(patterns<8) return false;
    const bool l=dna_identity_matrix(left),r=dna_identity_matrix(right);
    if(!l && !r) return false;
    const auto d=reinterpret_cast<std::uintptr_t>(dest);
    const auto bytes=static_cast<std::size_t>(patterns)*4*sizeof(double);
    for(const auto* p:{a,b}) {
        const auto v=reinterpret_cast<std::uintptr_t>(p);
        if((d>=v?d-v:v-d)<bytes) return false;
    }
    const double* x=l?a:b;
    const double* y=l?b:a;
    const double* m=l?right:left;
    const auto zero=vdupq_n_f64(0.);
    if(l && r) {
        for(int i=0;i<patterns;++i,x+=4,y+=4,dest+=4) {
            const auto p=vld1q_f64(x),q=vld1q_f64(x+2),s=vld1q_f64(y),t=vld1q_f64(y+2);
            if(vmaxvq_u32(vmaxq_u32(dna_high_words(p,q),dna_high_words(s,t)))>=0x7ff00000u) return false;
            vst1q_f64(dest,(p+zero)*(s+zero));
            vst1q_f64(dest+2,(q+zero)*(t+zero));
        }
        return true;
    }
    alignas(16) double columns[4][4];
    for(int j=0;j<4;++j) for(int i=0;i<4;++i) columns[j][i]=m[5*i+j];
    for(int i=0;i<patterns;++i,x+=4,y+=4,dest+=4) {
        const auto p=vld1q_f64(x),q=vld1q_f64(x+2);
        if(vmaxvq_u32(dna_high_words(p,q))>=0x7ff00000u) return false;
        // Preserve CPU4 projection order for the dense child.
        for(int j=0;j<4;j+=2) {
            const auto z=vld1q_f64(columns[0]+j)*y[0]+vld1q_f64(columns[1]+j)*y[1]+
                         vld1q_f64(columns[2]+j)*y[2]+vld1q_f64(columns[3]+j)*y[3];
            vst1q_f64(dest+j,((j?q:p)+zero)*z);
        }
    }
    return true;
}

inline bool dna_identity_pair(float*, const float*, const float*, const float*, const float*, int) {
    return false;
}

// CPU4 passes the active range of one category. Check the four real
// columns bitwise (including the sign of zero), never the padding column.
inline bool dna_identity_states(double* dest, const int* states, const double* tip,
                                const double* partials, const double* matrix, int patterns) {
    if (patterns <= 0) return true;
    if (!dna_identity_matrix(matrix)) return false;

    const auto d = reinterpret_cast<std::uintptr_t>(dest);
    const auto p = reinterpret_cast<std::uintptr_t>(partials);
    const auto count = static_cast<std::size_t>(patterns) * 4;
    if ((d >= p ? d - p : p - d) < count * sizeof(double)) return false;

    alignas(16) double columns[5][4];
    for (int j = 0; j < 5; ++j)
        for (int i = 0; i < 4; ++i) columns[j][i] = tip[5 * i + j];

    // On refusal CPU4 replays the category from the disjoint input.
    const auto apply = [&](std::size_t s, float64x2_t x, float64x2_t y) {
        const double* col = columns[states[s]];
        // The diagonal contributes p and all other products are +0,
        // even with FMA. Retain p + 0 before the final multiplication
        // to honor subnormal flushing and the sign of an underflowed result.
        const auto zero = vdupq_n_f64(0);
        vst1q_f64(dest + s * 4, vmulq_f64(vld1q_f64(col), vaddq_f64(x, zero)));
        vst1q_f64(dest + s * 4 + 2, vmulq_f64(vld1q_f64(col + 2), vaddq_f64(y, zero)));
    };
    // Share one reduction and branch across two sites.
    std::size_t i = 0;
    for (; i + 8 <= count; i += 8) {
        const auto x = vld1q_f64(partials + i), y = vld1q_f64(partials + i + 2);
        const auto a = vld1q_f64(partials + i + 4), b = vld1q_f64(partials + i + 6);
        if (vmaxvq_u32(vmaxq_u32(dna_high_words(x, y), dna_high_words(a, b))) >= 0x7ff00000u) return false;
        apply(i / 4, x, y);
        apply(i / 4 + 1, a, b);
    }
    if (i < count) {
        const auto x = vld1q_f64(partials + i), y = vld1q_f64(partials + i + 2);
        if (vmaxvq_u32(dna_high_words(x, y)) >= 0x7ff00000u) return false;
        apply(i / 4, x, y);
    }
    return true;
}

inline bool dna_identity_states(float*, const int*, const float*, const float*, const float*, int) {
    return false;
}

// One lane accumulates the even terms, the other the odd terms. These are
// the two independent sums used by the pinned generic BEAGLE kernel.
template<int Sites, bool FixedRight = false>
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
                if (!FixedRight) rs[k] += b * vld1q_f64(right + k * 20 + child);
            }
        }
        for (int k = 0; k < Sites; ++k)
            dest[k * 20 + parent] = vaddvq_f64(ls[k]) *
                (FixedRight ? right[k * 20 + parent] + 0. : vaddvq_f64(rs[k]));
    }
}

inline bool protein_partials(double* dest, const double* left, const double* right,
                             const double* lm, const double* rm, int patterns) {
    const bool fixed_left = protein_identity_operand(lm, left, patterns);
    if (fixed_left || protein_identity_operand(rm, right, patterns)) {
        const auto* x = fixed_left ? right : left;
        const auto* y = fixed_left ? left : right;
        const auto* matrix = fixed_left ? rm : lm;
        const auto* identity = fixed_left ? lm : rm;
        std::size_t offset = 0;
        for (; patterns >= 8; patterns -= 8, offset += 8 * 20)
            protein_partial_tile<8, true>(dest + offset, x + offset, y + offset, matrix, identity);
        for (; patterns > 0; --patterns, offset += 20)
            protein_partial_tile<1, true>(dest + offset, x + offset, y + offset, matrix, identity);
        return true;
    }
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
    if(protein_identity_states(dest,states,partials,tip_matrix,partial_matrix,patterns)) return true;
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
        if (States == 20) {
            // Keep four independent category maxima before reducing
            // across the categories for this site.
            auto second = maxima, third = maxima, fourth = maxima;
            for (int state = 0; state < 20; state += 2) {
                maxima = vmaxnmq_f64(maxima, vld1q_f64(first + state));
                second = vmaxnmq_f64(second, vld1q_f64(first + stride + state));
                third = vmaxnmq_f64(third, vld1q_f64(first + 2 * stride + state));
                fourth = vmaxnmq_f64(fourth, vld1q_f64(first + 3 * stride + state));
            }
            maxima = vmaxnmq_f64(vmaxnmq_f64(maxima, second), vmaxnmq_f64(third, fourth));
        } else {
            for (std::size_t category = 0; category < 4; ++category) {
                const double* row = first + category * stride;
                for (int state = 0; state < States; state += 2)
                    maxima = vmaxnmq_f64(maxima, vld1q_f64(row + state));
            }
        }
        double maximum = vmaxnmvq_f64(maxima);
        if (maximum == 0) maximum = 1;
        double log_maximum = 0;
        if (maximum != 1) {
            const bool divide=scale_requires_division(maximum);
            const auto scale=vdupq_n_f64(divide?maximum:1./maximum);
            for (std::size_t category = 0; category < 4; ++category) {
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
