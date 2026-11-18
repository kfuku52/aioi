// Development-only likelihood server. One fixed topology per process.
#include "aioi/error.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>

using namespace aioi;
int main(int argc, char** argv) {
    try {
        if (argc != 5) invalid("Expected species tree, mapping, gene tree, all|fixed");
        const Tree species = parse_newick(read_text(argv[1]), true);
        const Tree gene = parse_newick(read_text(argv[3]), false);
        const auto mapping = parse_mapping(read_text(argv[2]));
        QualityResult quality;
        for (const auto& s : species.leaf_labels()) quality.species[s] = Quality{};
        std::vector<Tree> roots;
        if (std::string(argv[4]) == "all") roots = root_candidates(gene);
        else if (std::string(argv[4]) == "fixed") roots = {gene};
        else invalid("Unknown root mode");
        std::cout << std::setprecision(17);
        DtlParameters rates;
        double eta;
        while (std::cin >> rates.duplication >> rates.transfer >> rates.loss >> eta) {
            try {
                UndatedDtl dtl(species, quality, mapping, rates);
                std::vector<double> values;
                for (const auto& root : roots)
                    values.push_back(dtl.evaluate(root, eta).log_likelihood);
                for (double value : values) std::cout << value << ' ';
                std::cout << std::endl;
            } catch (const Error& error) {
                const std::string message(error.what());
                if (message.find("subcritical") == std::string::npos &&
                    message.find("supercritical") == std::string::npos) throw;
                std::cout << "inadmissible" << std::endl;
            }
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
