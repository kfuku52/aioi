// Development-only proposal of one nearby tree, without fitting rates.
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/search.hpp"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>

namespace {
using namespace aioi;
struct Proposal {
    Tree tree;
    JointScore score;
};
}

int main(int argc, char** argv) {
    try {
        using namespace aioi;
        if (argc != 5 && argc != 7) throw std::runtime_error("species mapping alignment source_tree [datatype model]");
        const auto species = parse_newick(read_text(argv[1]), true);
        const auto mapping = parse_mapping(read_text(argv[2]));
        const auto alignment = parse_fasta(read_text(argv[3]), argc == 7 ? argv[5] : "aa");
        const auto source = parse_newick(read_text(argv[4]), false);
        std::map<std::string, std::size_t> observed;
        for (const auto& [gene, tip] : mapping) ++observed[tip];
        const auto quality = validate_quality({}, species.leaf_labels(), observed);
        UndatedDtl dl(species, quality, mapping, {.1, 0., .1});
        SequenceLikelihood sequence(alignment, make_substitution(parse_model(argc == 7 ? argv[6] : "WAG", alignment.datatype),
                                                                  alignment.datatype));
        std::vector<Proposal> proposals;
        auto add = [&](const CandidateTreeView& view) {
            const auto seq = sequence.evaluate(view);
            const auto rec = dl.evaluate(view, 0.).log_likelihood;
            proposals.push_back({view.tree(), {.sequence = seq, .reconciliation = rec, .objective = seq + rec}});
        };
        NniCandidates nni(source);
        while (nni.next()) add(nni.view());
        SprCandidates spr(source, 5);
        while (spr.next()) add(spr.view());
        std::vector<std::size_t> ids(proposals.size());
        constexpr std::size_t shortlist = 4;
        detail::candidate_score_prefix(ids, proposals, 0, shortlist);
        const auto count = std::min(shortlist, ids.size());
        std::size_t evaluations = proposals.size();
        Tree best;
        double best_score = -std::numeric_limits<double>::infinity();
        for (std::size_t i = 0; i < count; ++i) {
            const auto& candidate = proposals[ids[i]];
            auto retain = [&](const Tree& tree, double score) {
                if (score > best_score) {
                    best_score = score;
                    best = tree;
                }
            };
            retain(candidate.tree, candidate.score.objective);
            RootInsideReuse reuse(&dl, candidate.tree);
            RootCandidates roots(candidate.tree);
            while (roots.next()) {
                const auto rec = dl.evaluate(roots.view(), 0.).log_likelihood;
                ++evaluations;
                retain(roots.tree(), candidate.score.sequence + rec);
            }
        }
        if (best.nodes.empty()) throw std::runtime_error("No finite local candidate");
        std::cout << std::setprecision(17) << "{\"candidates\":" << proposals.size()
                  << ",\"evaluations\":" << evaluations << ",\"objective\":" << best_score
                  << ",\"tree\":" << json_string(canonical_newick(best)) << "}\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
