#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <limits>

namespace aioi::detail {

// SPR stores P(parent,child) at 4*child+parent. Compare entire matrices
// in that same orientation. Even at long distances the parent rows can
// differ by several ulps. Positive normal coefficients also certify that
// a vector of four positive zeros projects to four positive zeros.
inline bool shared_dna_projection(const std::array<double,16>& full,
                                  const std::array<double,16>& half) noexcept {
    return std::memcmp(full.data(),half.data(),16*sizeof(double))==0 &&
        std::ranges::all_of(full,[](double p) {
            return p>=std::numeric_limits<double>::min() && p<=1.;
        });
}

template<std::size_t N>
inline bool positive_zero_row(const double (&row)[N]) noexcept {
    std::uint64_t bits=0;
    for(double value:row) bits|=std::bit_cast<std::uint64_t>(value);
    return bits==0;
}

}
