#pragma once

#include <algorithm>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <iosfwd>
#include <optional>
#include <string_view>

namespace aioi::detail {
// VmHWM in /proc/self/status, or no value if unavailable or malformed.
std::optional<std::size_t> linux_peak_bytes(std::istream& status);

// Bytes available to optional workspaces. Zero means unknown or exhausted.
std::uint64_t available_workspace_bytes();

// A finite Linux RLIMIT_AS covers existing mappings as well as new allocations.
// Check in pages first to avoid overflow or underflow at a reduced limit.
inline std::uint64_t workspace_headroom(std::uint64_t available,std::uint64_t address_limit,
                                         std::uint64_t mapped_pages,std::uint64_t page_bytes) {
    if(!mapped_pages || !page_bytes || mapped_pages>address_limit/page_bytes) return 0;
    return std::min(available,address_limit-mapped_pages*page_bytes);
}

// A cgroup's children share its budget. Check every visible parent,
// counting the actual usage at that level, including sibling processes.
template<class Read>
std::uint64_t cgroup_headroom(std::uint64_t available,std::string_view member,Read read) {
    const auto number=[](std::string_view value,std::uint64_t& result) {
        if(value.empty()) return false;
        const auto end=value.data()+value.size();
        const auto parsed=std::from_chars(value.data(),end,result);
        return parsed.ec==std::errc{} && parsed.ptr==end;
    };
    if(!member.starts_with('/')) return 0;
    // A cgroup namespace can hide parents. Never walk above the mount.
    if(member=="/" || member.ends_with("/..") || member.find("/../")!=member.npos) member={};
    for(;;) {
        const auto limit=read(member,false);
        if(limit && *limit!="max") {
            std::uint64_t maximum=0,current=0;
            const auto usage=read(member,true);
            if(!number(*limit,maximum) || !usage || !number(*usage,current) || current>=maximum) return 0;
            available=std::min(available,maximum-current);
        }
        if(member.empty()) return available;
        member=member.substr(0,member.rfind('/'));
    }
}
}
