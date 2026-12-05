// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once

#include "beagle_private_row_pad.hpp"
#include <cstdint>
#include <cstring>
#include <type_traits>

#if AIOI_GNU_X86_ROW_PAD && defined(AIOI_BEAGLE_X86_PARTIALS)

namespace aioi_beagle {

template<class Cpu4>
class Cpu4RowPad final : public Cpu4, public RowPadUpload {
public:
    bool supports_row_pad() const noexcept override {
        return this->kPatternCount == 768 && this->kCategoryCount == 4 &&
               __builtin_cpu_supports("avx");
    }

    int upload_row_pad(int matrix_index, const double* matrix) noexcept override {
        if (!matrix || matrix_index < 0 || matrix_index >= this->kMatrixCount ||
            !row_pad_environment())
            return BEAGLE_ERROR_OUT_OF_RANGE;

        // Check all rows before touching the old matrix. Reject negative zero,
        // subnormals and non-probabilities without an FP comparison on NaNs.
        for (int i = 0; i < 64; ++i) {
            std::uint64_t bits;
            std::memcpy(&bits, matrix + i, sizeof bits);
            if (bits && (bits < 0x0010000000000000ULL || bits > 0x3ff0000000000000ULL))
                return BEAGLE_ERROR_OUT_OF_RANGE;
        }

        auto* destination = this->gTransitionMatrices[matrix_index];
        for (int row = 0; row < 16; ++row) {
            const auto* p = matrix + row * 4;
            std::memcpy(destination, p, 4 * sizeof(double));
            // Match the ordered four-state dense projection of [1,1,1,1].
            destination[4] = ((p[0] + p[1]) + p[2]) + p[3];
            destination += 5;
        }
        return BEAGLE_SUCCESS;
    }
};

} // namespace aioi_beagle

#endif
