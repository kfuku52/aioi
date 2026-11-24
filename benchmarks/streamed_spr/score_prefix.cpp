// Fixed-work sequence likelihood benchmark. Write each score so the caller can
// compare all candidates across builds, including candidates the search rejects.
#include "aioi/search.hpp"
#include <charconv>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>

int main(int argc, char** argv) {
    if (argc != 6) {
        std::cerr << "usage: score_prefix ALIGNMENT aa|dna ROOTED_TREE COUNT SCORES.bin\n";
        return 2;
    }
    try {
        const std::string_view token = argv[4];
        std::size_t count = 0;
        const auto parsed = std::from_chars(token.data(), token.data() + token.size(), count);
        if (parsed.ec != std::errc{} || parsed.ptr != token.data() + token.size() || count == 0)
            throw std::invalid_argument("COUNT must be a positive integer");
        if (std::string_view(argv[2]) != "aa" && std::string_view(argv[2]) != "dna")
            throw std::invalid_argument("Datatype must be aa or dna");
        const auto alignment = aioi::parse_fasta(aioi::read_text(argv[1]), argv[2]);
        const auto tree = aioi::parse_newick(aioi::read_text(argv[3]), false);
        const auto name = alignment.datatype == aioi::Datatype::aa ? "LG+R4" : "GTR+R4";
        const auto model = aioi::parse_model(name, alignment.datatype);
        aioi::SequenceLikelihood seq(alignment, aioi::make_substitution(model, alignment.datatype));
        std::ofstream scores(argv[5], std::ios::binary);
        scores.exceptions(std::ios::badbit | std::ios::failbit);
        auto write = [&](double value) {
            scores.write(reinterpret_cast<const char*>(&value), sizeof(value));
        };
        write(seq.evaluate(tree));
        const auto start = std::chrono::steady_clock::now();
        aioi::SprCandidates candidates(tree, 0);
        for (std::size_t i = 0; i < count; ++i) {
            if (!candidates.next()) throw std::runtime_error("SPR neighborhood exhausted before requested count");
            write(seq.evaluate(candidates.view()));
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        scores.close();
        std::cout << std::setprecision(10) << std::chrono::duration<double>(elapsed).count() << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
