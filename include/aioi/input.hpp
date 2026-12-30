#pragma once
#include "aioi/tree.hpp"
#include <cstdint>
#include <filesystem>
#include <map>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace aioi {
inline bool reconciliation_has_x1(std::string_view model) noexcept {
    return model=="DLX"||model=="DTLX";
}
inline bool reconciliation_has_transfer(std::string_view model) noexcept {
    return model=="DTL"||model=="DTLX";
}
enum class Datatype { dna, aa, codon };
std::string datatype_name(Datatype datatype);
struct Alignment {
    Datatype datatype = Datatype::dna;
    std::size_t columns = 0;
    std::size_t sites = 0;
    std::map<std::string, std::vector<std::uint64_t>> masks;
};
struct Model {
    std::string text;
    std::string base;
    std::string frequencies;
    std::string asrv = "constant";
    int categories = 1;
    bool invariant = false;
};
struct Table {
    std::vector<std::string> header;
    std::vector<std::map<std::string, std::string>> rows;
};
struct InputFile {
    std::filesystem::path path;
    std::string sha256;
    std::size_t decoded_bytes=0; // Before stripping the BOM or parsing text.
};
using InputFiles = std::map<std::string,InputFile>;
std::string read_text(const std::filesystem::path& path, const std::string& role, InputFiles* files);
std::string read_text(const std::filesystem::path& path);
double parse_number(std::string_view text, const std::string& context);
bool missing(std::string_view text);
Table parse_tsv(std::string_view text);
Alignment parse_fasta(std::string_view text, std::string_view datatype);
Model parse_model(std::string_view text, Datatype datatype);
std::map<std::string, std::string> parse_mapping(std::string_view text);
struct Quality {
    double detection = 1;
    std::string source = "unknown";
    std::string selected_from;
    std::map<std::string, std::string> supplied;
};
struct QualityResult {
    std::map<std::string, Quality> species;
    std::vector<std::string> warnings;
    std::string observation_mode;
};
QualityResult validate_quality(const std::optional<Table>& table,
    const std::vector<std::string>& species,
    const std::map<std::string, std::size_t>& observed,
    std::optional<double> default_detection = {}, double fragmented_weight = 0);

struct TimeMetadata {
    std::vector<double> ages; // Original input time, indexed by species NodeId.
    std::vector<double> epochs; // Distinct ages plus finite stem endpoint.
    double scale=1; // Original time units per internal time unit.
    double stem=0;
    std::string source, unit_label="relative-time";
};
std::string time_metadata_json(const TimeMetadata&, const Tree&);
struct ValidationOptions {
    std::filesystem::path species_tree, gene_tree, alignment, mapping;
    std::optional<std::filesystem::path> species_quality, species_metadata;
    std::string datatype = "auto", model;
    std::string species_units = "topology", dtl_mode = "auto";
    std::string time_unit="relative-time", undated_branch_model="constant";
    double dated_max_step=.005;
    std::string reconciliation = "DTLX", discordance_model = "X1";
    std::string x_rate = "auto", origin = "uniform", ascertainment = "at-least-one";
    std::optional<double> default_detection, stem_length;
    double fragmented_weight = 0;
};
namespace detail {
std::vector<std::filesystem::path> validation_input_paths(const ValidationOptions&);
std::size_t input_byte_limit(std::size_t limit,std::size_t resident);
std::size_t remaining_after_plain_inputs(std::size_t remaining,const std::vector<std::filesystem::path>&);
}
struct ValidationReport {
    Tree species_tree, gene_tree;
    Alignment alignment;
    Model model;
    QualityResult quality;
    std::string dtl_mode, species_units, reconciliation;
    std::optional<double> crown_height, stem_length;
    std::optional<TimeMetadata> time;
    std::string undated_branch_model="constant";
    double dated_max_step=.005;
    std::vector<std::string> warnings;
    std::map<std::string,std::string> mapping;
    InputFiles input_files; // Populated when the caller requests raw-byte provenance.
};
ValidationReport validate_inputs(const ValidationOptions& options, bool record_input_files);
ValidationReport validate_inputs(const ValidationOptions& options);
namespace detail {
// Parse the exact bytes already read and verified by the replay caller.
ValidationReport validate_loaded_inputs(const ValidationOptions&,std::map<std::string,std::string> texts);
}
std::string validation_json(const ValidationReport& report);
std::string json_string(std::string_view text);
}

