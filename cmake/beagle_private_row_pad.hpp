// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once

#include <libhmsbeagle/beagle.h>

#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && !defined(__FAST_MATH__)
#include <immintrin.h>
#define AIOI_GNU_X86_ROW_PAD 1
#else
#define AIOI_GNU_X86_ROW_PAD 0
#endif

namespace aioi_beagle {

// Only the bundled four-state CPU plugin implements this capability. The
// upstream BeagleImpl and its public transition setter retain their ABI.
class RowPadUpload {
public:
    virtual ~RowPadUpload() = default;
    virtual bool supports_row_pad() const noexcept = 0;
    virtual int upload_row_pad(int matrix_index, const double* matrix) noexcept = 0;
};

RowPadUpload* find_row_pad(int instance) noexcept;

inline bool row_pad_environment() noexcept {
#if AIOI_GNU_X86_ROW_PAD
    unsigned short x87;
    __asm__("fnstcw %0" : "=m"(x87));
    // The dense SSE adds can set inexact. Require it to be sticky already
    // before moving those adds from pruning into the matrix upload.
    return (_mm_getcsr() & 0xffe0u) == 0x1fa0u && x87 == 0x037fu;
#else
    return false;
#endif
}

} // namespace aioi_beagle
