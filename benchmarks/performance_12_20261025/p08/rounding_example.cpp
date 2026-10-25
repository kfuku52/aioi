// Unexecuted analytical reproduction, not a performance benchmark.
#include <bit>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>

int main() {
    volatile double supplied_a = .625;
    volatile double supplied_b = .1875;
    const long double a = supplied_a, b = supplied_b;
    const long double inverse = 1.L / a;
    const double division = static_cast<double>(b / a);
    const double reciprocal = static_cast<double>(b * inverse);
    const long double residual_division = std::abs(a * division - b);
    const long double residual_reciprocal = std::abs(a * reciprocal - b);
    const long double threshold = 1e-17 * static_cast<double>(b);
    std::cout << std::setprecision(21)
              << "long_double_digits=" << std::numeric_limits<long double>::digits
              << "\ndivision=" << division << "\nreciprocal=" << reciprocal
              << "\ndivision_bits=" << std::bit_cast<std::uint64_t>(division)
              << "\nreciprocal_bits=" << std::bit_cast<std::uint64_t>(reciprocal)
              << "\nresidual_division=" << residual_division
              << "\nresidual_reciprocal=" << residual_reciprocal
              << "\nthreshold=" << threshold << '\n';
}
