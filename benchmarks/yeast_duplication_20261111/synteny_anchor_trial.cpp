// Experimental fixed-tree decoder. The production executable is not modified.
#include "../../src/reconciliation/history.cpp"
#include "aioi/json.hpp"
#include "aioi/search.hpp"
#include <iostream>

namespace aioi {
namespace {
struct Anchor {
    std::string a, b;
    bool duplication;
    double probability;

    double score(bool d) const {
        return duplication == d ? std::log(probability) : std::log1p(-probability);
    }
};

struct AnchoredValues {
    Values values;
    unsigned anchors = 0;
};

class AnchoredDecoder {
public:
    AnchoredDecoder(Engine& engine, const Anchor& anchor) : engine_(engine), anchor_(anchor) {}

    const AnchoredValues& inside(NodeId id) {
        if (const auto found = cache_.find(id); found != cache_.end()) return found->second;
        return cache_.emplace(id, compute(id)).first->second;
    }

private:
    AnchoredValues join(const AnchoredValues& left, const AnchoredValues& right) {
        const auto combined = left.anchors | right.anchors;
        // The unique join that separates the endpoints is their MRCA on H.
        if (left.anchors == 0 || right.anchors == 0)
            return {engine_.join(left.values, right.values), combined};
        engine_.account();
        const auto& u = left.values;
        const auto& v = right.values;
        Values out;
        out.counts = u.counts;
        for (auto [name, count] : v.counts) out.counts[name] += count;
        out.cells.resize(engine_.species.nodes.size());
        double label = 0;
        for (auto [name, a] : u.counts) {
            const auto found = v.counts.find(name);
            if (found == v.counts.end()) continue;
            const auto b = found->second;
            label += std::lgamma(a + 1.) + std::lgamma(b + 1.) - std::lgamma(a + b + 1.);
        }
        const auto d_score = anchor_.score(true);
        const auto other_score = anchor_.score(false);
        for (auto s : engine_.order) {
            auto consider = [&](double event, HistoryKind kind, NodeId a, NodeId b, bool flip) {
                const auto& first = flip ? v.cells[a] : u.cells[a];
                const auto& second = flip ? u.cells[b] : v.cells[b];
                const double score = event + label + first.weight + second.weight;
                if (score > out.cells[s].weight) {
                    out.cells[s] = {score, std::make_shared<Trace>(
                        Trace{kind, s, "", first.trace, second.trace})};
                }
            };
            for (bool flip : {false, true}) consider(engine_.log_pd[s] + d_score, HistoryKind::duplication, s, s, flip);
            if (!engine_.species.nodes[s].leaf()) {
                auto c = engine_.species_children[s];
                for (bool flip : {false, true})
                    consider(engine_.log_ps[s] + other_score, HistoryKind::speciation, c[0], c[1], flip);
            }
            for (auto recipient : engine_.recipients[s])
                for (bool flip : {false, true})
                    consider(engine_.log_pt[s] + other_score, HistoryKind::transfer, s, recipient, flip);
        }
        engine_.close(out);
        return {std::move(out), combined};
    }

    AnchoredValues compute(NodeId id) {
        const auto& g = engine_.observed;
        if (g.nodes[id].leaf()) {
            const auto& gene = g.nodes[id].label;
            return {engine_.leaf(id), gene == anchor_.a ? 1U : gene == anchor_.b ? 2U : 0U};
        }
        const auto children = engine_.children(g, engine_.gid, id);
        const auto& left = inside(children[0]);
        const auto& right = inside(children[1]);
        auto best = join(left, right);
        const bool eligible = !g.nodes[children[0]].leaf() || !g.nodes[children[1]].leaf();
        engine_.channel(best.values, eligible ? 1 - engine_.eta : 1, id);
        if (engine_.eta == 0) return best;
        for (unsigned side = 0; side < 2; ++side) {
            const auto pair = children[side];
            if (g.nodes[pair].leaf()) continue;
            const auto sub = engine_.children(g, engine_.gid, pair);
            for (unsigned i = 0; i < 2; ++i) {
                const auto& other = side ? left : right;
                auto inner = join(inside(sub[i]), other);
                auto outer = join(inner, inside(sub[1 - i]));
                const unsigned latent_eligible = 1 + !g.nodes[sub[1 - i]].leaf();
                engine_.channel(outer.values, engine_.eta / (2 * latent_eligible), id, pair, i + 1);
                for (auto state : engine_.order) {
                    if (outer.values.cells[state].weight > best.values.cells[state].weight)
                        best.values.cells[state] = std::move(outer.values.cells[state]);
                }
            }
        }
        return best;
    }

    Engine& engine_;
    const Anchor& anchor_;
    std::map<NodeId, AnchoredValues> cache_;
};

using Labels = std::set<std::string>;

std::vector<Labels> leaf_sets(const Tree& tree) {
    std::vector<Labels> out(tree.nodes.size());
    for (auto n : postorder(tree)) {
        if (tree.nodes[n].leaf()) out[n].insert(tree.nodes[n].label);
        else for (auto child : tree.nodes[n].children) out[n].insert(out[child].begin(), out[child].end());
    }
    return out;
}

double evidence_score(const History& history, const Anchor& anchor) {
    const auto leaves = leaf_sets(history.latent_tree);
    for (const auto& event : history.events) {
        if (event.genes[1] == absent_node) continue;
        const auto& a = leaves.at(event.genes[0]);
        const auto& b = leaves.at(event.genes[1]);
        if ((a.contains(anchor.a) && b.contains(anchor.b)) || (a.contains(anchor.b) && b.contains(anchor.a)))
            return anchor.score(event.kind == HistoryKind::duplication);
    }
    invalid("Anchor endpoints were not separated exactly once in H");
}

struct Input {
    Tree species, gene;
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    std::string origin;
    bool ascertain;
};

struct Decoded {
    History history;
    DtlParameters rates;
    double eta;
    double evidence;
    double objective() const { return history.log_weight + evidence; }
};

std::optional<Decoded> try_decode(const Input& in, DtlParameters rates, double eta, const std::optional<Anchor>& anchor) {
    auto replay = [&](const History& h) {
        return replay_history(in.species, in.quality, in.mapping, rates, in.origin, in.ascertain, in.gene, eta, h);
    };
    if (!anchor) {
        auto h = traceback_history(in.species, in.quality, in.mapping, rates, in.origin, in.ascertain, in.gene, eta);
        if (std::abs(replay(h).log_weight - h.log_weight) > 1e-8) invalid("Unweighted replay mismatch");
        return Decoded{std::move(h), rates, eta, 0};
    }
    Engine engine(in.species, in.quality, in.mapping, rates, in.origin, in.ascertain, in.gene, eta, 8000000);
    AnchoredDecoder decoder(engine, *anchor);
    const auto& root = decoder.inside(in.gene.root);
    if (root.anchors != 3) invalid("Anchor endpoint is absent from G");
    History h;
    h.mapping = in.mapping;
    for (const auto& [name, quality] : in.quality.species) h.detection[name] = quality.detection;
    Ptr selected;
    double weighted = minus_inf;
    for (auto state : engine.order) {
        const double score = logp(engine.q[state]) + root.values.cells[state].weight;
        if (score > weighted) {
            weighted = score;
            h.origin = state;
            selected = root.values.cells[state].trace;
        }
    }
    if (!selected) return std::nullopt;
    h.latent_tree.root = engine.emit(selected, h);
    h.cells = engine.used;
    h.hidden_bound = engine.bound;
    const auto raw = replay(h);
    h.log_unconditional = raw.log_unconditional;
    h.log_correction = raw.log_ascertainment_correction;
    h.log_weight = raw.log_weight;
    const double evidence = evidence_score(h, *anchor);
    if (std::abs(weighted - (raw.log_unconditional + evidence)) > 1e-8) invalid("Anchor replay mismatch");
    return Decoded{std::move(h), rates, eta, evidence};
}

Decoded decode(const Input& in, DtlParameters rates, double eta, const std::optional<Anchor>& anchor) {
    auto candidate = try_decode(in, rates, eta, anchor);
    if (!candidate) invalid("No feasible anchored reconciliation");
    return std::move(*candidate);
}

Json labels_json(const Labels& labels) {
    Json::Array out;
    for (const auto& label : labels) out.emplace_back(label);
    return out;
}

Json compact(const Decoded& decoded) {
    const auto& h = decoded.history;
    const auto genes = leaf_sets(h.latent_tree);
    Json::Array duplications;
    std::size_t transfers = 0;
    for (const auto& event : h.events) {
        if (event.kind == HistoryKind::transfer) ++transfers;
        if (event.kind != HistoryKind::duplication) continue;
        const auto& a = genes[event.genes[0]];
        const auto& b = genes[event.genes[1]];
        duplications.emplace_back(Json::Array{labels_json(std::min(a, b)), labels_json(std::max(a, b))});
    }
    return Json::Object{{"duplications", std::move(duplications)}, {"T2", double(transfers)},
                        {"X", double(h.blocks.size())}, {"history_log_weight", h.log_weight},
                        {"evidence_log_weight", decoded.evidence}, {"objective", decoded.objective()},
                        {"eta", decoded.eta}, {"rates", Json::Array{decoded.rates.duplication,
                                                                   decoded.rates.transfer, decoded.rates.loss}}};
}

std::optional<Anchor> read_anchor(const std::filesystem::path& path, const Input& in) {
    const auto table = parse_tsv(read_text(path));
    if (table.header != std::vector<std::string>{"gene_a", "gene_b", "event", "probability"} ||
        table.rows.size() > 1) invalid("Expected zero or one row with gene_a, gene_b, event, probability");
    if (table.rows.empty()) return std::nullopt;
    const auto& row = table.rows.front();
    const auto& event = row.at("event");
    Anchor result{row.at("gene_a"), row.at("gene_b"), event == "D",
                  parse_number(row.at("probability"), "anchor probability")};
    if ((event != "D" && event != "other") || result.a == result.b ||
        !in.mapping.contains(result.a) || !in.mapping.contains(result.b) ||
        !(result.probability >= .5 && result.probability < 1))
        invalid("Anchor must identify two different leaves, D or other, and probability in [0.5, 1)");
    return result;
}

bool legal_rates(const Input& in, DtlParameters rates) {
    try {
        UndatedDtl model(in.species, in.quality, in.mapping, rates, in.origin, in.ascertain);
        return true;
    } catch (const Error& e) {
        if (e.code() != ExitCode::input) throw;
        return false;
    }
}

Json run(int argc, char** argv) {
    if (argc != 6) invalid("Usage: synteny-anchor-trial SPECIES MAPPING G RUN_JSON ANCHOR_TSV");
    const auto run = parse_json(read_text(argv[4]));
    const auto& model = run.at("model");
    const auto reconciliation = model.at("reconciliation").string();
    if (run.at("status").string() != "success" ||
        (reconciliation != "DL" && reconciliation != "DTL" && reconciliation != "DTLX") ||
        model.at("dtl_mode").string() != "undated" || run.at("undated_branch_model").string() != "constant")
        invalid("Expected a successful constant undated DL, DTL, or DTLX result");
    const auto& report = run.at("outputs").at("reconciliation_document").at("reconciliations").array().at(0);
    const auto& cond = report.at("model").at("conditions");
    Input in{parse_newick(read_text(argv[1]), true), parse_newick(read_text(argv[3]), false), {},
             parse_mapping(read_text(argv[2])), cond.at("origin").string(),
             cond.at("ascertainment").string() == "at-least-one"};
    for (const auto& [species, value] : cond.at("detection").object()) in.quality.species[species].detection = value.number();
    const auto& params = model.at("dtl_parameters");
    const DtlParameters fitted{params.at("duplication").number(), params.at("transfer").number(),
                               params.at("loss").number()};
    const bool uses_x = reconciliation == "DTLX";
    const double eta = uses_x ? model.at("eta").number() : 0.;
    if (reconciliation == "DL" && fitted.transfer != 0.)
        invalid("DL requires zero transfer rate");
    const auto anchor = read_anchor(argv[5], in);
    const auto baseline = decode(in, fitted, eta, std::nullopt);
    if (std::abs(baseline.history.log_weight - report.at("summary").at("log_weight").number()) > 1e-8)
        invalid("Fitted-state replay differs from ordinary search");
    auto neutral = baseline;
    auto selected = anchor && anchor->probability > .5 ? decode(in, fitted, eta, anchor) : baseline;
    const DtlParameters rescue{std::max(.1, fitted.duplication), fitted.transfer, std::max(.1, fitted.loss)};
    const double rescue_eta = uses_x ? std::clamp(eta, .25, .75) : 0.;
    std::string rescue_status = "unused";
    const bool rescue_possible = anchor && legal_rates(in, rescue);
    if (rescue_possible) {
        auto alternative = decode(in, rescue, rescue_eta, std::nullopt);
        auto anchored = anchor->probability > .5 ? decode(in, rescue, rescue_eta, anchor) : alternative;
        if (alternative.objective() > neutral.objective() + 1e-10) neutral = std::move(alternative);
        if (anchored.objective() > selected.objective() + 1e-10) selected = std::move(anchored);
        rescue_status = "scored";
    } else if (anchor) {
        rescue_status = "infeasible_rates";
    }
    Json comparison;
    if (anchor && anchor->duplication && anchor->probability > .5) {
        auto constrained = [&](bool duplication) {
            auto hard = *anchor;
            hard.duplication = duplication;
            hard.probability = 1.;
            auto best = try_decode(in, fitted, eta, hard);
            if (rescue_possible) {
                auto other = try_decode(in, rescue, rescue_eta, hard);
                if (other && (!best || other->objective() > best->objective())) best = std::move(other);
            }
            return best ? best->history.log_weight : minus_inf;
        };
        const auto d = constrained(true), other = constrained(false);
        const auto optional_score = [](double x) { return std::isfinite(x) ? Json(x) : Json(); };
        if (std::abs(std::max(d, other) - neutral.history.log_weight) > 1e-8)
            invalid("Constrained maxima do not recover the unweighted optimum");
        if (std::abs(std::max(d + anchor->score(true), other + anchor->score(false)) - selected.objective()) > 1e-8)
            invalid("Constrained maxima do not recover the weighted optimum");
        comparison = Json::Object{{"max_weight_with_pair_D", optional_score(d)},
                                  {"max_weight_without_pair_D", optional_score(other)},
                                  {"log_odds_for_D_to_tie", optional_score(std::max(0., other - d))}};
    }
    auto document = parse_json(history_document_json(
        in.species, in.gene, selected.history, selected.rates, in.origin, in.ascertain, selected.eta, reconciliation));
    if (anchor && anchor->probability > .5) {
        auto& document_object = std::get<Json::Object>(document.value);
        auto& rec = std::get<Json::Array>(document_object.at("reconciliations").value).front();
        auto& selection = std::get<Json::Object>(std::get<Json::Object>(rec.value).at("selection").value);
        selection["method"] = std::string("single_anchor_weighted_viterbi");
        selection["anchor"] = Json::Array{anchor->a, anchor->b, std::string(anchor->duplication ? "D" : "other"),
                                         anchor->probability};
        selection["anchor_log_weight"] = selected.evidence;
    }
    return Json::Object{{"baseline", compact(baseline)}, {"neutral", compact(neutral)},
                        {"anchored", compact(selected)}, {"alternate_status", rescue_status},
                        {"positive_anchor_profile", std::move(comparison)},
                        {"reconciliation_document", std::move(document)}};
}
}
}

int main(int argc, char** argv) {
    try {
        std::cout << aioi::run(argc, argv).dump() << '\n';
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
