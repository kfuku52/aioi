#include "aioi/detail/dtl_graft.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <charconv>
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
    if (argc != 8) {
        std::cerr << "usage: aioi_dtl_graft_check species.nwk genes.nwk mapping.tsv D T L radius\n";
        return 2;
    }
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
    auto grafts = aioi::detail::DtlGraftLikelihood::make(model, genes, 8, radius);
    if (!grafts) throw std::runtime_error("Input or fitted species operator is ineligible for graft scoring");

    aioi::SprCandidates moves(genes, radius);
    std::size_t count = 0;
    double largest_error = 0;
    while (moves.next()) {
        const auto move = moves.move();
        const auto candidate = grafts->score(move.pruned, move.target, std::numeric_limits<std::size_t>::max());
        if (!candidate) throw std::runtime_error("Graft scoring was interrupted");
        const double a = candidate->log_likelihood;
        const double b = model.evaluate(moves.view(), 0).log_likelihood;
        if (std::isfinite(a) && std::isfinite(b)) {
            largest_error = std::max(largest_error, std::abs(a - b));
        } else if (a != -std::numeric_limits<double>::infinity() || b != a)
            throw std::runtime_error("Candidate likelihoods disagree on feasibility or are invalid");
        ++count;
    }
    std::cout << std::setprecision(17) << "{\"radius\":" << radius << ",\"placements\":" << count
              << ",\"max_abs_log_difference\":" << largest_error << "}\n";
    return count && largest_error <= 1e-8 ? 0 : 1;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
