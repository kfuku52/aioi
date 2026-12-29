#pragma once
#include <filesystem>
#include <functional>
#include <iosfwd>
#include <limits>
#include <string>
#include <string_view>

namespace aioi::detail {
inline bool gzip_path(const std::filesystem::path& path) {
    return path.native().ends_with(".gz");
}

// Hash the physical stream as it is read. The limit applies to decoded bytes,
// including any BOM, across all members.
std::string read_bytes(const std::filesystem::path& path, std::string* digest,
                       std::size_t limit=std::numeric_limits<std::size_t>::max(),
                       std::string_view limit_context={});
// Standalone preflight only. Nonregular paths are deferred to the actual read.
std::size_t count_regular_gzip(const std::filesystem::path& path,std::size_t limit);
void write_gzip(const std::filesystem::path& path,const std::function<void(std::ostream&)>& write);
}
