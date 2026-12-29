#pragma once
#include "aioi/output.hpp"
#include <functional>
#include <map>
#include <ostream>

namespace aioi::detail {
using FileWriter = std::function<void(std::ostream&)>;
using OutputHashes = std::map<std::string,std::string>;

struct OutputPrefix {
    std::string base;
    bool gzip=false;
    static constexpr const char* analysis_suffixes[]={
        ".gene_tree.nwk",".species_quality.used.tsv",".search.jsonl",".diagnostics.json",".run.json"};
    static constexpr const char* history_suffixes[]={
        ".events.tsv",".history.json",".latent_tree.nwk",".reconciliation.json"};
    std::string data(const char* suffix) const {return base+suffix+(gzip?".gz":"");}
    std::string marker() const {return base+".completed.json";}
    std::string lock() const {return marker()+".writer-lock";}
    std::vector<std::filesystem::path> opposite_paths() const;
};

struct StreamedOutputFile {
    std::filesystem::path path;
    std::optional<FileWriter> contents;
};

// Writers run synchronously while staging. Publish the last member only after
// every writer succeeds, using the same rollback rules as write_output_bundle.
// If requested, collect physical member digests before invoking the last writer.
void write_streamed_output_bundle(const std::vector<StreamedOutputFile>& files,
                                  const std::filesystem::path& lock, bool force,
                                  const std::vector<std::filesystem::path>& inputs,
                                  const std::vector<std::filesystem::path>& reserved = {},
                                  OutputHashes* hashes = nullptr);
}
