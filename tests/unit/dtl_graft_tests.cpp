#include "aioi/detail/dtl_graft.hpp"
#include "aioi/search.hpp"
#include <array>
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
void check_score(const std::optional<aioi::ReconciliationScore>& fast,
                 const aioi::ReconciliationScore& reference) {
    auto close = [](double a, double b) { return a == b || std::abs(a - b) < 1e-9; };
    if (!fast || !close(fast->log_likelihood, reference.log_likelihood) ||
        !close(fast->log_unconditional, reference.log_unconditional) ||
        !close(fast->log_ascertainment_correction, reference.log_ascertainment_correction)) {
        throw std::runtime_error("Graft score differs from full dense reconciliation");
    }
}

std::size_t check_neighborhood(const aioi::Tree& genes, const aioi::UndatedDtl& model,
                               const aioi::UndatedDtl& reference, std::size_t radius) {
    auto scorer = aioi::detail::DtlGraftLikelihood::make(model, genes, 8, radius);
    if (!scorer)
        throw std::runtime_error("Expected a compact graft workspace");
    aioi::SprCandidates proposals(genes, radius);
    std::vector<std::pair<aioi::SprMove, aioi::ReconciliationScore>> replay;
    std::size_t checked = 0;
    while (proposals.next()) {
        const auto move = proposals.move();
        const auto full = reference.evaluate(proposals.tree(), 0);
        check_score(scorer->score(move.pruned, move.target, 100000), full);
        if (checked++ % 7 == 0)
            replay.emplace_back(move, full);
    }
    // Shortlist replays can seek across cut batches. A last comparison can
    // have only enough budget for one cut even when eight workers were requested.
    for (auto it = replay.rbegin(); it != replay.rend(); ++it) {
        check_score(scorer->score(it->first.pruned, it->first.target, 1), it->second);
    }
    return checked + replay.size();
}
}

int main() try {
    const auto species = aioi::parse_newick("((A,B),(C,(D,E)));", true);
    const auto genes = aioi::parse_newick("((((a,b),c),(d,(e,f))),((g,h),(i,j)));", false);
    const std::map<std::string, std::string> mapping{{"a", "A"}, {"b", "B"}, {"c", "C"}, {"d", "C"},
                                                     {"e", "D"}, {"f", "E"}, {"g", "B"}, {"h", "D"},
                                                     {"i", "E"}, {"j", "B"}};
    aioi::QualityResult quality;
    double rho = .2;
    for (const auto& label : species.leaf_labels()) {
        quality.species[label].detection = rho;
        rho += .14;
    }
    const std::array<aioi::DtlParameters, 3> rate_sets{{{.08, .12, .15}, {.01, 0, .1}, {.03, 1e-7, .55}}};
    std::size_t checked = 0;
    for (const auto rates : rate_sets) {
        for (const std::string origin : {"crown", "uniform"}) {
            for (bool condition : {false, true}) {
                aioi::UndatedDtl model(species, quality, mapping, rates, origin, condition);
                aioi::UndatedDtl reference(species, quality, mapping, rates, origin, condition, false, false);
                for (std::size_t radius : {0, 2, 4}) {
                    checked += check_neighborhood(genes, model, reference, radius);
                }
            }
        }
    }
    if (checked < 4000)
        throw std::runtime_error("Too few graft comparisons");
    std::cout << checked << " rooted likelihood comparisons\n";
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
