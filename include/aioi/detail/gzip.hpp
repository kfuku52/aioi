#pragma once
#include <filesystem>
#include <functional>
#include <iosfwd>
#include <limits>
#include <string>

namespace aioi::detail {
inline bool gzip_path(const std::filesystem::path& path) {
    return path.native().ends_with(".gz");
}

// Hash the physical stream as it is read. The limit applies to decoded bytes,
// including any BOM, across all members.
std::string read_bytes(const std::filesystem::path& path, std::string* digest,
                       std::size_t limit=std::numeric_limits<std::size_t>::max());
void write_gzip(const std::filesystem::path& path,const std::function<void(std::ostream&)>& write);
}
