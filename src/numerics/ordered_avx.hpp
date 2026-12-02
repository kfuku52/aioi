#pragma once
#if AIOI_NATIVE_AVX20_ENABLED
#include <algorithm>
#include <array>
#include <cstddef>
#include <immintrin.h>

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

}
#endif
