#include "aioi/detail/dtl_graft.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string_view>

namespace {
template <typename T> T number(std::string_view text) {
    T value{};
    const char* end = text.data() + text.size();
    const auto parsed = std::from_chars(text.data(), end, value);
    if (parsed.ec != std::errc{} || parsed.ptr != end || !std::isfinite(value) || value < 0)
        throw std::invalid_argument("Expected a finite nonnegative number");
    return value;
}
}

int main(int argc, char** argv) try {
    if (argc != 8 && argc != 11) {
        std::cerr << "usage: aioi_dtl_graft_check species.nwk genes.nwk mapping.tsv D T L radius"
                     " [verify|ordinary|graft placements workers]\n";
        return 2;
    }
    const std::string_view mode = argc == 11 ? argv[8] : "verify";
    if (mode != "verify" && mode != "ordinary" && mode != "graft")
        throw std::invalid_argument("Mode must be verify, ordinary or graft");
    const auto limit = argc == 11 ? number<std::size_t>(argv[9]) : std::numeric_limits<std::size_t>::max();
    const auto workers = argc == 11 ? number<unsigned>(argv[10]) : 8;
    const auto begin = std::chrono::steady_clock::now();
    const auto species = aioi::parse_newick(aioi::read_text(argv[1]), true);
    auto genes = aioi::parse_newick(aioi::read_text(argv[2]), false);
    if (genes.unrooted) {
        aioi::RootCandidates roots(genes);
        if (!roots.next()) throw std::invalid_argument("No rooting available for input gene tree");
        genes = roots.tree();
    }
    const auto mapping = aioi::parse_mapping(aioi::read_text(argv[3]));
    const aioi::DtlParameters rates{number<double>(argv[4]), number<double>(argv[5]), number<double>(argv[6])};
    const auto radius = number<std::size_t>(argv[7]);
    aioi::QualityResult quality;
    for (const auto& leaf : species.leaf_labels()) quality.species[leaf].detection = 1;
    aioi::UndatedDtl model(species, quality, mapping, rates);
    auto grafts = mode == "ordinary" ? nullptr : aioi::detail::DtlGraftLikelihood::make(model, genes, workers, radius);
    if (!grafts && mode != "ordinary")
        throw std::runtime_error("Input or fitted species operator is ineligible for graft scoring");
    const auto setup = std::chrono::steady_clock::now();

    aioi::SprCandidates moves(genes, radius);
    std::size_t count = 0;
    std::size_t finite = 0;
    double largest_error = 0;
    double sum = 0;
    while (count < limit && moves.next()) {
        const auto move = moves.move();
        double score;
        if (grafts) {
            const auto candidate = grafts->score(move.pruned, move.target, std::numeric_limits<std::size_t>::max());
            if (!candidate) throw std::runtime_error("Graft scoring was interrupted");
            score = candidate->log_likelihood;
        } else {
            score = model.evaluate(moves.view(), 0).log_likelihood;
        }
        if (mode == "verify") {
            const double reference = model.evaluate(moves.view(), 0).log_likelihood;
            if (std::isfinite(score) && std::isfinite(reference)) {
                largest_error = std::max(largest_error, std::abs(score - reference));
            } else if (score != -std::numeric_limits<double>::infinity() || reference != score) {
                throw std::runtime_error("Candidate likelihoods disagree on feasibility or are invalid");
            }
        }
        if (std::isfinite(score)) {
            sum += score;
            ++finite;
        } else if (score != -std::numeric_limits<double>::infinity()) {
            throw std::runtime_error("Nonfinite candidate likelihood");
        }
        ++count;
    }
    const auto end = std::chrono::steady_clock::now();
    std::cout << std::setprecision(17) << "{\"mode\":\"" << mode << "\",\"species_nodes\":" << species.nodes.size()
              << ",\"gene_tips\":" << genes.leaf_labels().size()
              << ",\"radius\":" << radius << ",\"placements\":" << count
              << ",\"finite\":" << finite << ",\"sum_log_likelihood\":" << sum
              << ",\"setup_seconds\":" << std::chrono::duration<double>(setup - begin).count()
              << ",\"scan_seconds\":" << std::chrono::duration<double>(end - setup).count()
              << ",\"max_abs_log_difference\":" << largest_error << "}\n";
    return count && largest_error <= 1e-8 ? 0 : 1;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
