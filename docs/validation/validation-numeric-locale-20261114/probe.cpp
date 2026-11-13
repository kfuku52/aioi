#include "aioi/input.hpp"
#include <algorithm>
#include "aioi/likelihood.hpp"
#include <iostream>
#include <locale>
#include <string>

struct DecimalComma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
    char do_thousands_sep() const override { return '.'; }
    std::string do_grouping() const override { return "\3"; }
};

int main(int argc, char**) {
    if (argc > 1) std::locale::global(std::locale(std::locale::classic(), new DecimalComma));
    std::string species, stem_text, rho_text;
    std::size_t sites;
    while (std::cin >> species >> stem_text >> rho_text >> sites) {
        aioi::ValidationReport report;
        report.species_tree = aioi::parse_newick(species, true);
        report.gene_tree = report.species_tree;
        report.alignment.datatype = aioi::Datatype::dna;
        report.alignment.columns = report.alignment.sites = sites;
        report.model = aioi::parse_model("JC", aioi::Datatype::dna);
        auto rho = aioi::parse_number(rho_text, "detection");
        for (const auto& name : report.species_tree.leaf_labels())
            report.quality.species[name].detection = rho;
        report.species_units = "time";
        report.dtl_mode = "dated";
        report.crown_height = aioi::validate_ultrametric(report.species_tree);
        report.stem_length = aioi::parse_number(stem_text, "stem");
        aioi::TimeMetadata time;
        time.ages.resize(report.species_tree.nodes.size());
        for (auto node : aioi::postorder(report.species_tree))
            for (auto child : report.species_tree.nodes[node].children)
                time.ages[node] = std::max(time.ages[node], time.ages[child] + *report.species_tree.nodes[child].length);
        time.scale = *report.crown_height;
        time.stem = *report.stem_length;
        time.epochs = time.ages;
        time.epochs.push_back(time.scale + time.stem);
        report.time = std::move(time);
        std::string json = aioi::validation_json(report);
        json.erase(std::remove(json.begin(), json.end(), '\n'), json.end());
        std::cout << json << '\n';
    }
}
