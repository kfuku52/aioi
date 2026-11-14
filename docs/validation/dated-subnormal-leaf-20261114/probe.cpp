#include "aioi/dated.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

int main() {
    std::cout << std::setprecision(17);
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream row(line);
        std::string species_newick, gene_newick, origin;
        std::string stem;
        bool condition;
        aioi::DtlParameters rates;
        row >> species_newick >> gene_newick >> stem >> origin >> condition
            >> rates.duplication >> rates.transfer >> rates.loss;
        if (!row) return 1;
        const auto species = aioi::parse_newick(species_newick, true);
        const auto genes = aioi::parse_newick(gene_newick, false);
        aioi::QualityResult quality;
        std::map<std::string, std::string> mapping;
        for (const auto& label : species.leaf_labels()) {
            std::string detection;
            row >> detection;
            quality.species[label].detection = aioi::parse_number(detection,"detection");
            mapping[label] = label;
        }
        aioi::TimeMetadata time;
        time.ages.resize(species.nodes.size());
        for (auto id : aioi::postorder(species)) {
            for (auto child : species.nodes[id].children) {
                time.ages[id] = std::max(time.ages[id],
                    time.ages[child] + *species.nodes[child].length);
            }
        }
        time.stem = aioi::parse_number(stem,"stem");
        time.scale = time.ages[species.root]>0 ? time.ages[species.root] : 1;
        try {
            const aioi::DatedDtl model(species, time, quality, mapping, rates, origin, condition, .02);
            const auto score = model.evaluate(genes);
            std::cout << "OK " << model.ascertainment_probability() << ' '
                      << score.log_unconditional << ' ' << score.log_likelihood << ' ' << score.log_ascertainment_correction << '\n';
        } catch (const aioi::Error& error) {
            std::cout << "ERROR " << static_cast<int>(error.code()) << ' ' << error.what() << '\n';
        }
    }
}
