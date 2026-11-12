// Development-only measure of conditional event decoding.
#include "aioi/event_decision.hpp"
#include "aioi/input.hpp"
#include "aioi/json.hpp"
#include "aioi/timing.hpp"
#include <iostream>
#include <stdexcept>

namespace {
using namespace aioi;
struct Input {
    Tree species;
    Tree genes;
    std::map<std::string, std::string> mapping;
    DtlParameters rates;
    double eta;
    std::string model;
};

std::string balanced(const std::vector<std::string>& nodes, std::size_t a, std::size_t b) {
    if (b - a == 1) return nodes[a];
    const auto mid = a + (b - a) / 2;
    return "(" + balanced(nodes, a, mid) + "," + balanced(nodes, mid, b) + ")";
}

Input synthetic(std::size_t leaves, const std::string& model) {
    if ((leaves != 16 && leaves != 32 && leaves != 64) || (model != "DTL" && model != "DTLX"))
        throw std::runtime_error("Unknown synthetic case");
    std::vector<std::string> species;
    std::vector<std::string> lineages;
    std::map<std::string, std::string> mapping;
    for (unsigned i = 0; i < 8; ++i) {
        species.push_back("s" + std::to_string(i));
        std::vector<std::string> genes;
        for (unsigned j = 0; j < leaves / 8; ++j) {
            genes.push_back("g" + std::to_string(i) + "_" + std::to_string(j));
            mapping[genes.back()] = species.back();
        }
        lineages.push_back(balanced(genes, 0, genes.size()));
    }
    return {parse_newick(balanced(species, 0, species.size()) + ";", true),
            parse_newick(balanced(lineages, 0, lineages.size()) + ";", false),
            std::move(mapping), {.12, .04, .2}, model == "DTLX" ? .15 : 0., model};
}

Input real(char** argv) {
    const auto document = parse_json(read_text(argv[5]));
    const auto& model = document.at("model");
    const auto& rates = model.at("dtl_parameters");
    return {parse_newick(read_text(argv[2]), true), parse_newick(read_text(argv[3]), false),
            parse_mapping(read_text(argv[4])),
            {rates.at("duplication").number(), rates.at("transfer").number(), rates.at("loss").number()},
            model.at("eta").number(), model.at("reconciliation").string()};
}
}

int main(int argc, char** argv) {
    try {
        const bool profiling = argc >= 2 && std::string(argv[1]) == "profile";
        if (argc != 4 && argc != 6) throw std::runtime_error("profile|plain leaves model OR species G mapping run");
        const auto input = argc == 4 ? synthetic(std::stoul(argv[2]), argv[3]) : real(argv);
        std::map<std::string, std::size_t> observed;
        for (const auto& [gene, tip] : input.mapping) ++observed[tip];
        const auto quality = validate_quality({}, input.species.leaf_labels(), observed);
        EventDecisionOptions options;
        options.mode = "conditional";
        options.decoder = "sampled";
        options.draws = 512;
        options.candidates = 128;
        TimingSession timing(profiling);
        const auto result = event_decision_json(input.species, quality, input.mapping, input.rates, "uniform",
                                                true, input.genes, input.eta, input.model, 0., options);
        std::cout << result << '\n';
        if (profiling) std::cerr << timing.json() << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
