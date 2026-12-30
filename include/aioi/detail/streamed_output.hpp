#pragma once
#include "aioi/output.hpp"
#include <functional>
#include <map>
#include <ostream>
#include <variant>

namespace aioi { struct Json; }
namespace aioi::detail {
void write_document(std::ostream& out,const Json& value);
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
    OutputPrefix recovery() const {return {base+".interrupted",gzip};}
    std::vector<std::filesystem::path> opposite_paths() const;
    std::vector<std::filesystem::path> reserved_for_analysis() const;
    std::vector<std::filesystem::path> all_paths() const;
};

// Copy a completed earlier member within the same staging directory.
// Each destination remains an independent file after publication.
struct StagedCopy { std::size_t index; };
struct StreamedOutputFile {
    std::filesystem::path path;
    std::optional<std::variant<FileWriter,StagedCopy>> contents;
};

// Writers run synchronously while staging. Publish the last member only after
// every writer succeeds, using the same rollback rules as write_output_bundle.
// If requested, collect physical member digests before invoking the last writer.
void write_streamed_output_bundle(const std::vector<StreamedOutputFile>& files,
                                  const std::filesystem::path& lock, bool force,
                                  const std::vector<std::filesystem::path>& inputs,
                                  const std::vector<std::filesystem::path>& reserved = {},
                                  OutputHashes* hashes = nullptr,
                                  const std::function<void()>& before_commit = {});
}
