#pragma once
#if AIOI_NATIVE_AVX20_ENABLED
#include <algorithm>
#include <array>
#include <cstddef>
#include <immintrin.h>
#include <cpuid.h>

namespace aioi::detail::dense_avx {

inline bool available() {
    static const bool supported = [] {
        __builtin_cpu_init();
        return __builtin_cpu_supports("avx") != 0;
    }();
    return supported;
}

// Vector lanes correspond to the eight independent right-hand sides. Each
// dot product visits its matrix coefficients in the scalar implementation's order.
template<std::size_t Rows>
__attribute__((target("avx")))
inline void products(const double* matrix, std::size_t size, const double* tile,
                     std::array<std::array<double, 8>, Rows>& result) {
    __m256d low[Rows], high[Rows];
    for (std::size_t row = 0; row < Rows; ++row) {
        low[row] = _mm256_setzero_pd();
        high[row] = _mm256_setzero_pd();
    }
    for (std::size_t column = 0; column < size; ++column) {
        const auto left = _mm256_loadu_pd(tile + 8 * column);
        const auto right = _mm256_loadu_pd(tile + 8 * column + 4);
        for (std::size_t row = 0; row < Rows; ++row) {
            const auto value = _mm256_set1_pd(matrix[row * size + column]);
            low[row] = _mm256_add_pd(low[row], _mm256_mul_pd(value, left));
            high[row] = _mm256_add_pd(high[row], _mm256_mul_pd(value, right));
        }
    }
    for (std::size_t row = 0; row < Rows; ++row) {
        _mm256_storeu_pd(result[row].data(), low[row]);
        _mm256_storeu_pd(result[row].data() + 4, high[row]);
    }
}

__attribute__((target("avx")))
inline void forward(const double* matrix, std::size_t size, double* tile) {
    // Four rows share the initial portion of their triangular substitution.
    // Solved rows within the group are published before dependent updates.
    constexpr std::size_t group = 4;
    for (std::size_t begin = 0; begin < size; begin += group) {
        const auto count = std::min(group, size - begin);
        __m256d low[group], high[group];
        for (std::size_t row = 0; row < count; ++row) {
            low[row] = _mm256_loadu_pd(tile + 8 * (begin + row));
            high[row] = _mm256_loadu_pd(tile + 8 * (begin + row) + 4);
        }
        for (std::size_t column = 0; column < begin; ++column) {
            const auto left = _mm256_loadu_pd(tile + 8 * column);
            const auto right = _mm256_loadu_pd(tile + 8 * column + 4);
            for (std::size_t row = 0; row < count; ++row) {
                const auto value = _mm256_set1_pd(matrix[(begin + row) * size + column]);
                low[row] = _mm256_sub_pd(low[row], _mm256_mul_pd(value, left));
                high[row] = _mm256_sub_pd(high[row], _mm256_mul_pd(value, right));
            }
        }
        for (std::size_t row = 0; row < count; ++row) {
            const auto index = begin + row;
            for (std::size_t column = begin; column < index; ++column) {
                const auto value = _mm256_set1_pd(matrix[index * size + column]);
                low[row] = _mm256_sub_pd(low[row], _mm256_mul_pd(value, _mm256_loadu_pd(tile + 8 * column)));
                high[row] = _mm256_sub_pd(high[row], _mm256_mul_pd(value, _mm256_loadu_pd(tile + 8 * column + 4)));
            }
            _mm256_storeu_pd(tile + 8 * index, low[row]);
            _mm256_storeu_pd(tile + 8 * index + 4, high[row]);
        }
    }
}

inline bool available_512() {
    static const bool supported = [] {
        __builtin_cpu_init();
        return __builtin_cpu_supports("avx512f") != 0;
    }();
    return supported;
}

// Preserve the eight independent sums and their final scalar order.
// A fused product would round differently from the generic x86 loop.
#if defined(__GNUC__) && !defined(__clang__)
__attribute__((optimize("fp-contract=off")))
#endif
__attribute__((target("avx512f")))
inline double dot_512(const double* g, const double* x, std::size_t n) {
#if defined(__clang__)
#pragma clang fp contract(off)
#endif
    auto sum = _mm512_setzero_pd();
    std::size_t i = 0;
    for (; n - i >= 8; i += 8)
        sum = _mm512_add_pd(sum, _mm512_mul_pd(_mm512_loadu_pd(g + i), _mm512_loadu_pd(x + i)));
    // GCC and Clang support direct lane access. Avoid the temporary
    // array store that faults under GCC 15 ASan.
    double dot = 0.;
    dot += sum[0];
    dot += sum[1];
    dot += sum[2];
    dot += sum[3];
    dot += sum[4];
    dot += sum[5];
    dot += sum[6];
    dot += sum[7];
    for (; i < n; ++i)
        dot += g[i] * x[i];
    return dot;
}

__attribute__((target("avx512f")))
inline void update_lu_panel(double* row,const double* matrix,std::size_t size,
                            std::size_t begin,std::size_t end) {
    std::size_t j=end;
    for(;size-j>=32;j+=32) {
        auto a=_mm512_loadu_pd(row+j);
        auto b=_mm512_loadu_pd(row+j+8);
        auto c=_mm512_loadu_pd(row+j+16);
        auto d=_mm512_loadu_pd(row+j+24);
        for(std::size_t p=begin;p<end;++p) {
            const auto multiplier=_mm512_set1_pd(row[p]);
            const auto* pivot=matrix+p*size+j;
            a=_mm512_sub_pd(a,_mm512_mul_pd(multiplier,_mm512_loadu_pd(pivot)));
            b=_mm512_sub_pd(b,_mm512_mul_pd(multiplier,_mm512_loadu_pd(pivot+8)));
            c=_mm512_sub_pd(c,_mm512_mul_pd(multiplier,_mm512_loadu_pd(pivot+16)));
            d=_mm512_sub_pd(d,_mm512_mul_pd(multiplier,_mm512_loadu_pd(pivot+24)));
        }
        _mm512_storeu_pd(row+j,a);
        _mm512_storeu_pd(row+j+8,b);
        _mm512_storeu_pd(row+j+16,c);
        _mm512_storeu_pd(row+j+24,d);
    }
    for(std::size_t p=begin;p<end;++p)
        for(std::size_t tail=j;tail<size;++tail) row[tail]-=row[p]*matrix[p*size+tail];
}

__attribute__((target("avx512f"))) inline void forward_512(const double* matrix, std::size_t n, double* x) {
    constexpr std::size_t rows_per_group = 8;
    for (std::size_t i = 0; i < n; i += rows_per_group) {
        const auto count = std::min(rows_per_group, n - i);
        __m512d rows[rows_per_group];
        for (std::size_t r = 0; r < count; ++r)
            rows[r] = _mm512_loadu_pd(x + 8 * (i + r));
        for (std::size_t j = 0; j < i; ++j) {
            const auto v = _mm512_loadu_pd(x + 8 * j);
            for (std::size_t r = 0; r < count; ++r) {
                const auto a = _mm512_set1_pd(matrix[(i + r) * n + j]);
                rows[r] = _mm512_sub_pd(rows[r], _mm512_mul_pd(a, v));
            }
        }
        for (std::size_t r = 0; r < count; ++r) {
            const auto index = i + r;
            for (std::size_t j = i; j < index; ++j)
                rows[r] = _mm512_sub_pd(
                    rows[r], _mm512_mul_pd(_mm512_set1_pd(matrix[index * n + j]), _mm512_loadu_pd(x + 8 * j)));
            _mm512_storeu_pd(x + 8 * index, rows[r]);
        }
    }
}

__attribute__((target("avx")))
inline void backward(const double* matrix, std::size_t size, double* tile) {
    for (std::size_t row = size; row-- > 0;) {
        auto low = _mm256_loadu_pd(tile + 8 * row);
        auto high = _mm256_loadu_pd(tile + 8 * row + 4);
        for (std::size_t column = row + 1; column < size; ++column) {
            const auto value = _mm256_set1_pd(matrix[row * size + column]);
            low = _mm256_sub_pd(low, _mm256_mul_pd(value, _mm256_loadu_pd(tile + 8 * column)));
            high = _mm256_sub_pd(high, _mm256_mul_pd(value, _mm256_loadu_pd(tile + 8 * column + 4)));
        }
        const auto diagonal = _mm256_set1_pd(matrix[row * size + row]);
        _mm256_storeu_pd(tile + 8 * row, _mm256_div_pd(low, diagonal));
        _mm256_storeu_pd(tile + 8 * row + 4, _mm256_div_pd(high, diagonal));
    }
}

// The two-tile solve improved EPYC Genoa but lost wall time on Xeon 6966P.
inline bool use_paired_backward() {
    static const bool supported = [] {
        if (!available_512() || !__builtin_cpu_is("amd")) return false;
        unsigned signature, ebx, ecx, edx;
        if (!__get_cpuid(1, &signature, &ebx, &ecx, &edx)) return false;
        const unsigned family = ((signature >> 8) & 15) + ((signature >> 20) & 255);
        const unsigned model = ((signature >> 4) & 15) | ((signature >> 12) & 240);
        return family == 0x19 && model == 0x11;
    }();
    return supported;
}

__attribute__((target("avx512f")))
inline void backward_pair(const double* matrix, std::size_t n, double* x, double* y) {
    for (std::size_t i=n;i-- > 0;) {
        auto a=_mm512_loadu_pd(x+8*i);
        auto b=_mm512_loadu_pd(y+8*i);
        for (std::size_t j=i+1;j<n;++j) {
            const auto coefficient=_mm512_set1_pd(matrix[i*n+j]);
            a=_mm512_sub_pd(a,_mm512_mul_pd(coefficient,_mm512_loadu_pd(x+8*j)));
            b=_mm512_sub_pd(b,_mm512_mul_pd(coefficient,_mm512_loadu_pd(y+8*j)));
        }
        const auto diag=_mm512_set1_pd(matrix[i*n+i]);
        _mm512_storeu_pd(x+8*i,_mm512_div_pd(a,diag));
        _mm512_storeu_pd(y+8*i,_mm512_div_pd(b,diag));
    }
}

}
#endif
