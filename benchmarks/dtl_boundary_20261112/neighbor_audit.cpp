// Development-only final-state neighborhood diagnostic. No search or refit.
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/json.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <set>
#include <stdexcept>

namespace {
using namespace aioi;
struct Proposal {
    JointScore score;
    bool target;
    bool rooted_target;
};
void collect(std::set<std::size_t>& selected, const std::vector<Proposal>& proposals,
             unsigned axis, std::size_t count) {
    std::vector<std::size_t> indices(proposals.size());
    detail::candidate_score_prefix(indices, proposals, axis, count);
    selected.insert(indices.begin(), indices.begin() + std::min(count, indices.size()));
}
}

int main(int argc, char** argv) {
    try {
        using namespace aioi;
        if (argc != 7) throw std::runtime_error("species mapping alignment source_tree target_tree source_run");
        const auto species = parse_newick(read_text(argv[1]), true);
        const auto mapping = parse_mapping(read_text(argv[2]));
        const auto alignment = parse_fasta(read_text(argv[3]), "aa");
        const auto source = parse_newick(read_text(argv[4]), false);
        const auto target = parse_newick(read_text(argv[5]), false);
        const auto run = parse_json(read_text(argv[6]));
        const auto& rates = run.at("model").at("dtl_parameters");
        const DtlParameters fitted{rates.at("duplication").number(), rates.at("transfer").number(),
                                   rates.at("loss").number()};
        if (source.leaf_labels() != target.leaf_labels()) {
            auto a = source.leaf_labels(), b = target.leaf_labels();
            std::sort(a.begin(), a.end());
            std::sort(b.begin(), b.end());
            if (a != b) throw std::runtime_error("Source and target leaves differ");
        }
        std::map<std::string, std::size_t> observed;
        for (const auto& [gene, tip] : mapping) ++observed[tip];
        const auto quality = validate_quality({}, species.leaf_labels(), observed);
        SequenceLikelihood sequence(alignment, make_substitution(parse_model("WAG", alignment.datatype),
                                                                  alignment.datatype));
        UndatedDtl ordinary(species, quality, mapping, fitted);
        UndatedDtl boundary(species, quality, mapping, {.1, 0., .1});

        const auto target_rooted = canonical_newick(target, false);
        std::set<std::string> target_roots{target_rooted};
        for (const auto& tree : root_candidates(target))
            target_roots.insert(canonical_newick(tree, false));
        std::vector<Proposal> dtl, dl;
        auto add = [&](const CandidateTreeView& view) {
            const auto tree_key = canonical_newick(view.tree(), false);
            const double seq = sequence.evaluate(view);
            const auto rec = ordinary.evaluate(view, 0.).log_likelihood;
            const auto boundary_rec = boundary.evaluate(view, 0.).log_likelihood;
            const bool is_target = target_roots.contains(tree_key);
            const bool is_rooted_target = tree_key == target_rooted;
            dtl.push_back({{.sequence = seq, .reconciliation = rec, .objective = seq + rec}, is_target, is_rooted_target});
            dl.push_back({{.sequence = seq, .reconciliation = boundary_rec, .objective = seq + boundary_rec}, is_target, is_rooted_target});
        };
        NniCandidates nni(source);
        while (nni.next()) add(nni.view());
        SprCandidates spr(source, 5);
        while (spr.next()) add(spr.view());

        std::set<std::size_t> ordinary_set, boundary_set;
        collect(ordinary_set, dtl, 0, 24);
        collect(ordinary_set, dtl, 1, 4);
        collect(ordinary_set, dtl, 2, 4);
        for (std::size_t i = 0; i < 4 && i < dtl.size(); ++i) ordinary_set.insert(i * dtl.size() / 4);
        collect(boundary_set, dl, 0, 4);
        auto matches = [&](const std::set<std::size_t>& ids) {
            return std::count_if(ids.begin(), ids.end(), [&](auto id) {return dtl[id].target;});
        };
        std::cout << "{\"total\":" << dtl.size()
                  << ",\"incumbent_is_target\":" << (target_roots.contains(canonical_newick(source, false)) ? "true" : "false")
                  << ",\"reachable\":" << std::count_if(dtl.begin(), dtl.end(), [](const auto& p) {return p.target;})
                  << ",\"rooted_reachable\":" << std::count_if(dtl.begin(), dtl.end(), [](const auto& p) {return p.rooted_target;})
                  << ",\"reachable_finite\":" << std::count_if(dtl.begin(), dtl.end(), [](const auto& p) {
                        return p.target && std::isfinite(p.score.objective);
                    })
                  << ",\"ordinary_shortlist_size\":" << ordinary_set.size()
                  << ",\"ordinary_shortlist_matches\":" << matches(ordinary_set)
                  << ",\"boundary_shortlist_matches\":" << matches(boundary_set) << "}\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
