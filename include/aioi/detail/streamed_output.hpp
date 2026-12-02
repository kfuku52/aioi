#pragma once
#include "aioi/output.hpp"
#include <functional>
#include <ostream>

namespace aioi::detail {
using FileWriter = std::function<void(std::ostream&)>;

struct StreamedOutputFile {
    std::filesystem::path path;
    std::optional<FileWriter> contents;
};

// Writers run synchronously while staging. Publish the last member only after
// every writer succeeds, using the same rollback rules as write_output_bundle.
void write_streamed_output_bundle(const std::vector<StreamedOutputFile>& files,
                                  const std::filesystem::path& lock, bool force,
                                  const std::vector<std::filesystem::path>& inputs,
                                  const std::vector<std::filesystem::path>& reserved = {});
}
