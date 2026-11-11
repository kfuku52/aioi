// Standalone benchmark driver. Reuse the production sampler in this translation
// unit so that the experimental selection rule needs no CLI or library change.
#include "../../src/reconciliation/event_decision.cpp"
#include "../../src/reconciliation/history.cpp"
#include <iostream>

namespace aioi {
namespace {
constexpr std::size_t draws = 4096;
constexpr double margin = .25;
constexpr double lambda = .25;
constexpr double tolerance = 1e-8;
using Split = std::array<Labels, 2>;

Split split(Labels a, Labels b) {
    if (b < a) std::swap(a, b);
    return {std::move(a), std::move(b)};
}

struct Profile {
    std::vector<Split> splits;
    Json::Array duplications;
    std::size_t transfers = 0;
    double dcs = 0;
};

Profile profile(const Tree& species, const History& h) {
    std::vector<Labels> genes(h.latent_tree.nodes.size()), clades(species.nodes.size());
    std::vector<std::set<std::string>> taxa(h.latent_tree.nodes.size());
    for (auto n : postorder(species)) {
        if (species.nodes[n].leaf()) clades[n] = {species.nodes[n].label};
        else for (auto c : species.nodes[n].children) clades[n] = unite(clades[n], clades[c]);
    }
    for (auto n : postorder(h.latent_tree)) {
        const auto& node = h.latent_tree.nodes[n];
        if (node.leaf()) {
            genes[n] = {node.label};
            taxa[n] = {h.mapping.at(node.label)};
        } else for (auto c : node.children) {
            genes[n] = unite(genes[n], genes[c]);
            taxa[n].insert(taxa[c].begin(), taxa[c].end());
        }
    }
    Profile out;
    for (const auto& event : h.events) {
        if (event.kind == HistoryKind::transfer) ++out.transfers;
        if (event.kind != HistoryKind::duplication) continue;
        const auto [a, b] = event.genes;
        const auto sorted = split(genes[a], genes[b]);
        std::size_t common = 0;
        for (const auto& name : taxa[a]) common += taxa[b].contains(name);
        out.dcs += static_cast<double>(common) / (taxa[a].size() + taxa[b].size() - common);
        out.splits.push_back(sorted);
        out.duplications.emplace_back(Json::Array{labels(sorted[0]), labels(sorted[1]), labels(clades[event.species])});
    }
    if (!out.splits.empty()) out.dcs /= out.splits.size();
    return out;
}

struct State {
    Tree species, gene;
    std::map<std::string, std::string> mapping;
    QualityResult quality;
    DtlParameters rates;
    std::string origin;
    bool conditioned;
    double eta;
};

// The marked state requires the designated D. Its leaves are unique, so a
// binary join can contain the designated event in at most one child.
struct RequiredDuplication {
    Engine& engine;
    const Split& target;
    std::map<NodeId, Labels> tips;
    std::map<NodeId, Values> cache;

    Values empty() const { return {{}, std::vector<Cell>(engine.species.nodes.size())}; }

    static bool possible(const Values& value) {
        return std::any_of(value.cells.begin(), value.cells.end(),
                           [](const Cell& c) { return std::isfinite(c.weight); });
    }

    Values at_duplication(const Values& left, const Values& right) {
        auto value = empty();
        value.counts = left.counts;
        for (const auto& [taxon, count] : right.counts) value.counts[taxon] += count;
        double label = 0;
        for (const auto& [taxon, a] : left.counts) {
            const auto found = right.counts.find(taxon);
            if (found == right.counts.end()) continue;
            const auto b = found->second;
            label += std::lgamma(a + 1.) + std::lgamma(b + 1.) - std::lgamma(a + b + 1.);
        }
        for (auto state : engine.order) {
            auto d = engine.log_pd[state] + label;
            auto a = left.cells[state].weight, b = right.cells[state].weight;
            value.cells[state].weight = std::max(d + a + b, d + b + a);
        }
        engine.close(value);
        return value;
    }

    Values join(const Values& left, const Values& right, const Values& marked_left, const Values& marked_right,
                const Labels& a, const Labels& b) {
        if (split(a, b) == target) return at_duplication(left, right);
        if (possible(marked_left)) return engine.join(marked_left, right);
        if (possible(marked_right)) return engine.join(left, marked_right);
        return empty();
    }

    const Values& marked(NodeId id) {
        auto [entry, inserted] = cache.try_emplace(id, empty());
        if (!inserted || engine.observed.nodes[id].leaf()) return entry->second;
        auto [a, b] = engine.children(engine.observed, engine.gid, id);
        const auto eta = engine.eta;
        auto& best = entry->second;
        const auto merge = [&](Values candidate, double factor) {
            engine.channel(candidate, factor, id);
            for (auto state : engine.order) {
                if (candidate.cells[state].weight > best.cells[state].weight)
                    best.cells[state] = std::move(candidate.cells[state]);
            }
            if (best.counts.empty() && !candidate.counts.empty()) best.counts = std::move(candidate.counts);
        };
        const bool eligible = !engine.observed.nodes[a].leaf() || !engine.observed.nodes[b].leaf();
        if (!eligible || eta < 1)
            merge(join(engine.inside(a), engine.inside(b), marked(a), marked(b), tips.at(a), tips.at(b)),
                  eligible ? 1 - eta : 1);
        if (eta > 0) {
            for (const auto& [pair, other] : {std::pair{a, b}, std::pair{b, a}}) {
                if (engine.observed.nodes[pair].leaf()) continue;
                auto [c, d] = engine.children(engine.observed, engine.gid, pair);
                for (const auto& [first, last] : {std::pair{c, d}, std::pair{d, c}}) {
                    const auto& f = engine.inside(first);
                    const auto& o = engine.inside(other);
                    const auto& l = engine.inside(last);
                    auto raw = engine.join(f, o);
                    auto raw_marked = join(f, o, marked(first), marked(other), tips.at(first), tips.at(other));
                    auto outer = join(raw, l, raw_marked, marked(last), unite(tips.at(first), tips.at(other)), tips.at(last));
                    merge(std::move(outer), eta / (2 * (1 + !engine.observed.nodes[last].leaf())));
                }
            }
        }
        return best;
    }

    double log_weight() {
        for (auto n : postorder(engine.observed)) {
            if (engine.observed.nodes[n].leaf()) tips[n] = {engine.observed.nodes[n].label};
            else for (auto child : engine.observed.nodes[n].children) tips[n] = unite(tips[n], tips.at(child));
        }
        const auto& value = marked(engine.observed.root);
        double best = minus_inf;
        for (auto state : engine.order) best = std::max(best, logp(engine.q[state]) + value.cells[state].weight);
        return engine.conditioned ? best - std::log(engine.z) : best;
    }
};

void check(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

History representative(const State& s) {
    return traceback_history(s.species, s.quality, s.mapping, s.rates,
                             s.origin, s.conditioned, s.gene, s.eta);
}

void verify(const State& s, const History& h) {
    auto replay = replay_history(s.species, s.quality, s.mapping, s.rates,
                                 s.origin, s.conditioned, s.gene, s.eta, h);
    check(std::abs(replay.log_weight - h.log_weight) < tolerance, "Independent history replay differs");
}

template<class Consume>
void sample(const State& s, Consume consume) {
    UndatedDtl backend(s.species, s.quality, s.mapping, s.rates, s.origin, s.conditioned);
    Primitive primitive(s.species, s.quality, s.mapping, s.rates, s.origin, backend);
    std::mt19937_64 rng(0x2742ab8ed6130c7fULL);
    Sampler sampler(s.gene, backend, primitive, s.eta, rng);
    for (std::size_t i = 0; i < draws; ++i) {
        History h;
        std::set<std::string> events;
        sampler.draw(events, &h);
        if (!s.conditioned) {
            h.log_correction = 0;
            h.log_weight = h.log_unconditional;
        }
        consume(h);
    }
}

Json summarize(const State& s, const History& h) {
    auto p = profile(s.species, h);
    return Json::Object{{"duplications", std::move(p.duplications)}, {"dcs", p.dcs},
                        {"log_weight", h.log_weight}, {"visible_T", double(p.transfers)},
                        {"X", double(h.blocks.size())}};
}

Json rerank(const State& s, const History& baseline) {
    auto selected = baseline;
    const auto ref = profile(s.species, baseline);
    double best = baseline.log_unconditional + lambda * ref.dcs;
    bool changed = false;
    std::size_t in_band = 0, differing_dcs = 0;
    std::set<std::string> species;
    for (const auto& [gene, taxon] : s.mapping) species.insert(taxon);
    const bool single_copy = species.size() == s.mapping.size();
    sample(s, [&](const History& h) {
        check(h.log_unconditional <= baseline.log_unconditional + tolerance, "Sample exceeds Viterbi optimum");
        const auto p = profile(s.species, h);
        check(!single_copy || p.dcs == 0, "Species-overlap signal in one-copy input");
        if (p.splits.size() != ref.splits.size() || h.log_unconditional < baseline.log_unconditional - margin) return;
        ++in_band;
        differing_dcs += std::abs(p.dcs - ref.dcs) > tolerance;
        const auto objective = h.log_unconditional + lambda * p.dcs;
        if (objective > best + tolerance) {
            selected = h;
            best = objective;
            changed = true;
        }
    });
    check(!single_copy || !changed, "DCS changed one-copy output");
    check(profile(s.species, selected).splits.size() == ref.splits.size(), "D count changed");
    verify(s, selected);
    return Json::Object{{"baseline", summarize(s, baseline)}, {"selected", summarize(s, selected)},
                        {"changed", changed}, {"sampled", double(draws)}, {"in_band", double(in_band)},
                        {"different_dcs_in_band", double(differing_dcs)}};
}

struct Maximum {
    std::size_t draws = 0;
    std::optional<History> best;
    void consider(const History& h, bool sampled) {
        draws += sampled;
        if (!best || h.log_weight > best->log_weight) best = h;
    }
    Json json(const State& s) const {
        if (best) verify(s, *best);
        return Json::Object{{"draws", double(draws)}, {"best", best ? summarize(s, *best) : Json()}};
    }
};

Json diagnose(const State& s, const History& baseline, const Split& expected) {
    Maximum exact, other, transfer, x;
    auto consider = [&](const History& h, bool sampled) {
        const auto p = profile(s.species, h);
        if (std::find(p.splits.begin(), p.splits.end(), expected) != p.splits.end()) exact.consider(h, sampled);
        else {
            other.consider(h, sampled);
            if (p.transfers) transfer.consider(h, sampled);
            if (!h.blocks.empty()) x.consider(h, sampled);
        }
    };
    consider(baseline, false);
    sample(s, [&](const History& h) {
        check(h.log_weight <= baseline.log_weight + tolerance, "Diagnostic sample exceeds Viterbi optimum");
        consider(h, true);
    });
    Engine engine(s.species, s.quality, s.mapping, s.rates, s.origin, s.conditioned, s.gene, s.eta, 8000000);
    const double constrained = RequiredDuplication{engine, expected, {}, {}}.log_weight();
    check(constrained <= baseline.log_weight + tolerance, "Constrained D exceeds unconstrained maximum");
    if (exact.best)
        check(constrained >= exact.best->log_weight - tolerance, "Constrained D is worse than a witnessed history");
    if (exact.best && std::abs(exact.best->log_weight - baseline.log_weight) < tolerance)
        check(std::abs(constrained - baseline.log_weight) < tolerance, "Required D fails to reproduce baseline");
    UndatedDtl backend(s.species, s.quality, s.mapping, s.rates, s.origin, s.conditioned);
    return Json::Object{{"D_rate", s.rates.duplication}, {"T_rate", s.rates.transfer}, {"L_rate", s.rates.loss},
                        {"eta", s.eta}, {"summed_reconciliation", backend.evaluate(s.gene, s.eta).log_likelihood},
                        {"best_unconstrained", summarize(s, baseline)}, {"exact_D", exact.json(s)},
                        {"other", other.json(s)}, {"other_with_visible_T", transfer.json(s)},
                        {"other_with_X", x.json(s)}, {"sampled", double(draws)},
                        {"exact_D_maximum", std::isfinite(constrained) ? Json(constrained) : Json()}};
}

Json run(int argc, char** argv) {
    check(argc == 5 || argc == 6, "Usage: probe SPECIES MAPPING G RUN_JSON [COPY_LABELS]");
    const auto run = parse_json(read_text(argv[4]));
    const auto& model = run.at("model");
    check(run.at("status").string() == "success" && model.at("reconciliation").string() == "DTLX",
          "Expected a successful DTLX fit");
    const auto& document = run.at("outputs").at("reconciliation_document").at("reconciliations").array().at(0);
    const auto& conditions = document.at("model").at("conditions");
    const auto& rates = model.at("dtl_parameters");
    State s{parse_newick(read_text(argv[1]), true), parse_newick(read_text(argv[3]), false),
            parse_mapping(read_text(argv[2])), {},
            {rates.at("duplication").number(), rates.at("transfer").number(), rates.at("loss").number()},
            model.at("origin").at("mode").string(), model.at("ascertainment").string() == "at-least-one",
            model.at("eta").number()};
    for (const auto& [species, value] : conditions.at("detection").object()) {
        s.quality.species[species].detection = value.number();
    }
    auto baseline = representative(s);
    verify(s, baseline);
    check(std::abs(baseline.log_weight - document.at("summary").at("log_weight").number()) < tolerance,
          "Baseline replay does not reproduce the ordinary search history weight");
    if (argc == 5) return rerank(s, baseline);
    const auto input_labels = parse_json(read_text(argv[5]));
    Labels a, b;
    for (const auto& [g, phase] : input_labels.object()) (phase.number() == 0 ? a : b).push_back(g);
    check(!a.empty() && !b.empty(), "Expected both ancestral copies");
    auto expected = split(a, b);
    auto fitted = diagnose(s, baseline, expected);
    Json floored;
    if (s.rates.duplication < .1) {
        s.rates.duplication = .1;
        auto floor_baseline = representative(s);
        verify(s, floor_baseline);
        floored = diagnose(s, floor_baseline, expected);
    }
    s.rates.duplication = .1;
    s.rates.loss = .1;
    auto dl = diagnose(s, representative(s), expected);
    s.rates.transfer = .1;
    s.eta = .5;
    auto interior = diagnose(s, representative(s), expected);
    return Json::Object{{"fitted", std::move(fitted)}, {"duplication_floor", std::move(floored)},
                        {"DL_positive", std::move(dl)}, {"interior", std::move(interior)}};
}
}
}

int main(int argc, char** argv) {
    try {
        std::cout << aioi::run(argc, argv).dump() << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
