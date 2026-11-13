#include "aioi/dated.hpp"
#include "aioi/error.hpp"
#include "aioi/tree.hpp"
#include <iomanip>
#include <iostream>
#include <string>

int main() {
    std::cout << std::setprecision(17);
    for (std::string line; std::getline(std::cin, line);) {
        try {
            const auto species = aioi::parse_newick(line, true);
            const auto weights = aioi::substitution_branch_weights(species);
            std::cout << "OK";
            for (double weight : weights) std::cout << ' ' << weight;
            std::cout << '\n';
        } catch (const aioi::Error& error) {
            std::cout << "ERROR " << static_cast<int>(error.code()) << ' ' << error.what() << '\n';
        }
    }
}
