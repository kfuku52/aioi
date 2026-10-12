#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <set>

namespace aioi {
namespace {
double probability(double value, const std::string& name) {
    if (!std::isfinite(value) || value < 0 || value > 1) invalid(name + " must be a fraction in [0,1]; percentages are not auto-converted");
    return value;
}
std::string field(const std::map<std::string,std::string>& row, const std::string& name) {
    const auto item = row.find(name);
    return item == row.end() ? "" : item->second;
}
}
QualityResult validate_quality(const std::optional<Table>& table,
    const std::vector<std::string>& species,
    const std::map<std::string,std::size_t>& observed,
    std::optional<double> default_detection, double fragmented_weight) {
    probability(fragmented_weight, "fragmented weight");
    if (default_detection) probability(*default_detection, "default detection");
    const std::set<std::string> valid_species(species.begin(),species.end());
    const std::set<std::string> allowed_columns{"species","source","completeness","detection_prob",
        "busco_complete","busco_single","busco_duplicated","busco_fragmented","busco_missing","busco_n",
        "busco_lineage","busco_version","assessed_input","notes"};
    std::map<std::string,std::map<std::string,std::string>> rows;
    if (table) {
        if (std::find(table->header.begin(),table->header.end(),"species") == table->header.end()) invalid("Quality TSV requires species column");
        for (const auto& name : table->header) if (!allowed_columns.contains(name)) unsupported("Unknown quality TSV column: " + name);
        for (const auto& row : table->rows) {
            const auto& id = row.at("species");
            if (!valid_species.contains(id)) invalid("Quality species is absent from tree: " + id);
            if (!rows.emplace(id,row).second) invalid("Duplicate quality species: " + id);
        }
    }
    QualityResult result;
    result.observation_mode = table ? "species-bernoulli" : default_detection ? "explicit-default" : "complete-assumption";
    if (!table && !default_detection) result.warnings.push_back("No quality file: complete detection rho=1 is assumed for every species");
    for (const auto& id : species) {
        Quality quality;
        const auto item = rows.find(id);
        if (item != rows.end()) quality.supplied = item->second;
        const auto& row = quality.supplied;
        std::map<std::string,double> values;
        for (const std::string name : {"completeness","detection_prob","busco_complete","busco_single","busco_duplicated","busco_fragmented","busco_missing"}) {
            const auto text = field(row,name);
            if (!missing(text)) values[name] = probability(parse_number(text,id + ":" + name), id + ":" + name);
        }
        const auto busco_n = field(row,"busco_n");
        if (!missing(busco_n)) {
            const double n = parse_number(busco_n, id + ":busco_n");
            if (n < 1 || std::floor(n) != n) invalid("busco_n must be a positive integer");
        }
        const auto source = field(row,"source");
        if (!missing(source)) {
            const std::set<std::string> sources{"genome","transcriptome","mixed","other","unknown"};
            if (!sources.contains(source)) invalid("Unknown quality source: " + source);
            quality.source = source;
        }
        std::optional<double> busco_complete;
        if (values.contains("busco_complete")) busco_complete = values.at("busco_complete");
        if (values.contains("busco_single") && values.contains("busco_duplicated")) {
            const double sum = probability(values.at("busco_single") + values.at("busco_duplicated"), id + ":BUSCO S+D");
            if (busco_complete && std::abs(*busco_complete - sum) > .002 + 1e-12) invalid("BUSCO C != S+D beyond rounding tolerance for " + id);
            if (!busco_complete) busco_complete = sum;
        }
        if (busco_complete && values.contains("busco_fragmented") && values.contains("busco_missing")) {
            const double sum = *busco_complete + values.at("busco_fragmented") + values.at("busco_missing");
            if (std::abs(sum - 1) > .002 + 1e-12) invalid("BUSCO C+F+M != 1 for " + id);
        }
        if (values.contains("completeness") && busco_complete && std::abs(values.at("completeness") - *busco_complete) > .002)
            result.warnings.push_back(id + ": completeness differs from BUSCO C; detection source priority is recorded");
        if (values.contains("detection_prob")) { quality.detection = values.at("detection_prob"); quality.selected_from = "detection_prob"; }
        else if (values.contains("completeness")) { quality.detection = values.at("completeness"); quality.selected_from = "completeness"; }
        else if (busco_complete) {
            quality.detection = probability(*busco_complete + fragmented_weight * (values.contains("busco_fragmented") ? values.at("busco_fragmented") : 0), id + ":C+wF");
            quality.selected_from = values.contains("busco_complete") ? "busco_complete" : "busco_single+busco_duplicated";
            if (fragmented_weight > 0 && values.contains("busco_fragmented")) quality.selected_from += "+weighted_fragmented";
        } else if (default_detection) { quality.detection = *default_detection; quality.selected_from = "default-detection"; }
        else if (!table) { quality.detection = 1; quality.selected_from = "complete-assumption"; }
        else invalid("Missing detection information for " + id + "; supply --default-detection explicitly");
        if (quality.selected_from.starts_with("busco") || quality.selected_from == "completeness")
            result.warnings.push_back(id + ": completeness is an uncalibrated copy-detection proxy; species Bernoulli sampling is an approximation");
        const auto count = observed.find(id);
        if (quality.detection == 0 && count != observed.end() && count->second > 0) invalid("Observed sequence has rho=0 in species " + id);
        if (quality.detection == 1) result.warnings.push_back(id + ": rho=1 strictly excludes undetected extant copies");
        result.species.emplace(id,std::move(quality));
    }
    return result;
}
}

