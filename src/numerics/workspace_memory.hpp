#pragma once

#include <algorithm>
#include <cstdint>

namespace aioi::detail {
// Bytes available to optional workspaces. Zero means unknown or exhausted.
std::uint64_t available_workspace_bytes();

// A finite Linux RLIMIT_AS covers existing mappings as well as new allocations.
// Check in pages first to avoid overflow or underflow at a reduced limit.
inline std::uint64_t workspace_headroom(std::uint64_t available,std::uint64_t address_limit,
                                         std::uint64_t mapped_pages,std::uint64_t page_bytes) {
    if(!mapped_pages || !page_bytes || mapped_pages>address_limit/page_bytes) return 0;
    return std::min(available,address_limit-mapped_pages*page_bytes);
}
}
