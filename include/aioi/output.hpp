#pragma once
#include <filesystem>
#include <optional>
#include <string_view>
#include <vector>

namespace aioi {
struct OutputFile {
    std::filesystem::path path;
    // A missing value withdraws an obsolete member in the same transaction.
    std::optional<std::string_view> contents;
};
void check_output_path(const std::filesystem::path&, bool force,
                       const std::vector<std::filesystem::path>& protected_paths);
// All destinations share a parent. The final file is the publication marker.
void write_output_bundle(const std::vector<OutputFile>&, const std::filesystem::path& lock,
                         bool force, const std::vector<std::filesystem::path>& inputs,
                         const std::vector<std::filesystem::path>& reserved = {});
}
