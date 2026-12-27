// Experimental fixed-root starting tree only. Re-evaluate with the full ML search.
#include "aioi/error.hpp"
#include "aioi/input.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/search.hpp"

#include <algorithm>
#include <array>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {
using aioi::Alignment;
using aioi::NodeId;
using aioi::Tree;
using Mapping = std::map<std::string, std::string>;
using Mask = std::uint32_t; // All 20 amino acid states fit, including ambiguous sets.
using Costs = std::array<std::int64_t, 3>; // current, send child 0 out, send child 1 out

void require(bool ok, const char* message) {
    if (!ok) throw std::logic_error(message);
}

// Share the exact keys across both traversals. Leaf and fork IDs are disjoint.
struct Shapes {
    std::map<std::string, NodeId> species;
    std::map<std::pair<NodeId, NodeId>, NodeId> forks;

    NodeId leaf(const std::string& name) {
        return species.try_emplace(name, species.size() + forks.size()).first->second;
    }
    NodeId join(NodeId a, NodeId b) {
        return forks.try_emplace(std::minmax(a, b), species.size() + forks.size()).first->second;
    }
};

struct Index {
    std::vector<NodeId> order, side, shape;
};

Index inspect(const Tree& t, const Mapping& mapping, Shapes& keys) {
    const auto n = t.nodes.size();
    const auto& root = t.nodes.at(t.root);
    if (t.unrooted || root.parent || root.children.size() != 2)
        aioi::invalid("Expected a rooted binary gene tree");
    Index x{{t.root}, std::vector<NodeId>(n, n), std::vector<NodeId>(n)};
    x.side[t.root] = t.root;
    for (std::size_t i = 0; i < x.order.size(); ++i) {
        const auto id = x.order[i];
        const auto& node = t.nodes[id];
        if (id != t.root && !node.length) aioi::invalid("Missing nonroot branch length");
        if (!node.leaf() && node.children.size() != 2) aioi::invalid("Nonbinary gene tree");
        for (auto c : node.children) {
            require(c < n && x.side[c] == n && t.nodes[c].parent == id, "Invalid tree links");
            x.side[c] = id == t.root ? c : x.side[id];
            x.order.push_back(c);
        }
    }
    require(x.order.size() == n, "Disconnected gene tree");
    if (mapping.size() != (n + 1) / 2) aioi::invalid("Mapping size differs from tip count");
    for (auto i = x.order.rbegin(); i != x.order.rend(); ++i) {
        const auto& node = t.nodes[*i];
        if (node.leaf()) {
            const auto it = mapping.find(node.label);
            if (it == mapping.end()) aioi::invalid("Unmapped tip: " + node.label);
            x.shape[*i] = keys.leaf(it->second);
        } else {
            x.shape[*i] = keys.join(x.shape[node.children[0]], x.shape[node.children[1]]);
        }
    }
    return x;
}

struct Edge {
    NodeId p, v, s;
    Costs cost{};
};

std::vector<Edge> centers(const Tree& t) {
    std::vector<Edge> edges;
    for (NodeId p = 0; p < t.nodes.size(); ++p) {
        if (p == t.root || t.nodes[p].leaf()) continue;
        const auto& children = t.nodes[p].children;
        for (unsigned i : {0u, 1u}) {
            const auto v = children[i];
            if (!t.nodes[v].leaf() && *t.nodes[v].length <= 1e-6)
                edges.push_back({p, v, children[1-i]});
        }
    }
    return edges;
}

Mask join(Mask a, Mask b) {
    const auto common = a & b;
    return common ? common : a | b;
}

int steps(Mask a, Mask b, Mask c, Mask d) {
    return !(a & b) + !(c & d) + !(join(a, b) & join(c, d));
}

// down[u] summarizes u's subtree, up[u] everything beyond its incoming edge.
// The root is degree two, so each child's outside message is just the other side.
template<class Emit>
void fitch_sites(const Tree& t, const Index& x, const Alignment& aln,
                 std::vector<Edge>& edges, Emit emit) {
    const auto n = t.nodes.size();
    if (aln.masks.size() != (n + 1) / 2) aioi::invalid("FASTA size differs from tip count");
    std::vector<const std::uint64_t*> tips(n);
    for (auto u : x.order) {
        const auto& node = t.nodes[u];
        if (!node.leaf()) continue;
        const auto it = aln.masks.find(node.label);
        if (it == aln.masks.end()) aioi::invalid("Missing sequence: " + node.label);
        tips[u] = it->second.data();
    }
    if (edges.empty()) return;
    constexpr std::size_t width = 64;
    using Row = std::array<Mask, width>;
    std::vector<Row> down(n), up(n);
    for (std::size_t start = 0; start < aln.sites; start += width) {
        const auto count = std::min(width, aln.sites - start);
        for (auto it = x.order.rbegin(); it != x.order.rend(); ++it) {
            const auto u = *it;
            if (tips[u]) {
                for (std::size_t j = 0; j < count; ++j)
                    down[u][j] = static_cast<Mask>(tips[u][start+j]);
            } else {
                const auto& c = t.nodes[u].children;
                for (std::size_t j = 0; j < count; ++j)
                    down[u][j] = join(down[c[0]][j], down[c[1]][j]);
            }
        }
        for (auto p : x.order) {
            const auto& c = t.nodes[p].children;
            if (c.empty()) continue;
            for (unsigned i : {0u, 1u}) {
                const auto v = c[i], s = c[1-i];
                if (t.nodes[v].leaf()) continue;
                for (std::size_t j = 0; j < count; ++j)
                    up[v][j] = p == t.root ? down[s][j] : join(down[s][j], up[p][j]);
            }
        }
        for (auto& e : edges) {
            const auto& c = t.nodes[e.v].children;
            for (std::size_t j = 0; j < count; ++j) {
                const auto a = down[c[0]][j], b = down[c[1]][j];
                const auto s = down[e.s][j], d = up[e.p][j];
                emit(e, start+j, Costs{steps(a,b,s,d), steps(s,b,a,d), steps(a,s,b,d)});
            }
        }
    }
}

struct Choice {
    aioi::NniMove move;
    NodeId parent;
    std::int64_t gain, margin;
};

std::vector<Choice> rank_moves(const Tree& t, const Index& x, const std::vector<Edge>& edges,
                               int threshold) {
    std::vector<Choice> choices;
    for (const auto& e : edges) {
        const auto& cost = e.cost;
        const unsigned which = cost[1] < cost[2] ? 0 : 1;
        const auto gain = cost[0] - cost[1+which];
        const auto margin = cost[2-which] - cost[1+which];
        if (!margin || gain < threshold) continue;
        const auto outgoing = t.nodes[e.v].children[which];
        if (x.shape[outgoing] == x.shape[e.s])
            choices.push_back({{e.v, which}, e.p, gain, margin});
    }
    std::sort(choices.begin(), choices.end(), [](const Choice& a, const Choice& b) {
        if (a.gain != b.gain) return a.gain > b.gain;
        if (a.margin != b.margin) return a.margin > b.margin;
        return a.move.child < b.move.child; // input Newick preorder
    });
    return choices;
}

struct Counts {
    std::size_t centers, candidates, swaps;
};

Counts make_start(Tree& t, const Mapping& mapping, const Alignment& aln, int threshold) {
    Shapes keys;
    const auto root = t.root;
    const auto children = t.nodes.at(root).children;
    const auto before = inspect(t, mapping, keys);
    auto edges = centers(t);
    fitch_sites(t, before, aln, edges, [](Edge& e, std::size_t, Costs site) {
        for (unsigned k = 0; k < 3; ++k) e.cost[k] += site[k];
    });
    const auto choices = rank_moves(t, before, edges, threshold);
    Counts counts{edges.size(), choices.size(), 0};
    std::vector<bool> used(t.nodes.size());
    // Disjoint endpoints own disjoint child lists. A whole endpoint subtree
    // may move, but its internal child slots and the planned swaps stay valid.
    for (const auto& choice : choices) {
        const auto p = choice.parent, v = choice.move.child;
        if (used[p] || used[v]) continue;
        used[p] = used[v] = true;
        require(t.nodes[v].parent == p, "Stale NNI center");
        aioi::apply_nni(t, choice.move);
        t.nodes[v].length = .01;
        ++counts.swaps;
    }
    const auto after = inspect(t, mapping, keys);
    require(t.root == root && t.nodes[root].children == children && before.side == after.side,
            "Root split changed");
    require(before.shape == after.shape, "Rooted species shape changed");
    return counts;
}

// canonical_newick omits internal labels and the optional root length.
std::string newick(const Tree& t) {
    std::string out;
    auto write = [&](auto&& self, NodeId id) -> void {
        const auto& node = t.nodes[id];
        if (!node.leaf()) {
            out += '(';
            self(self, node.children[0]);
            out += ',';
            self(self, node.children[1]);
            out += ')';
        }
        if (!node.label.empty()) {
            out += '\'';
            for (char c : node.label) {
                out += c;
                if (c == '\'') out += c;
            }
            out += '\'';
        }
        if (node.length) {
            char buf[32];
            const auto [end, ec] = std::to_chars(buf, buf + sizeof buf, *node.length);
            require(ec == std::errc{}, "Cannot format branch length");
            out += ':';
            out.append(buf, end);
        }
    };
    write(write, t.root);
    out += ';';
    return out;
}

// Tiny independent oracle. Minimize the number of changed edges for each
// possible node state on the entire rooted tree (Sankoff with unit costs).
int parsimony(const Tree& t, const Alignment& aln, std::size_t site) {
    const unsigned states = aln.datatype == aioi::Datatype::dna ? 4 : 20;
    constexpr int impossible = 1000000;
    std::vector<std::array<int, 20>> dp(t.nodes.size());
    for (auto u : aioi::postorder(t)) {
        const auto& node = t.nodes[u];
        if (node.leaf()) {
            const auto mask = aln.masks.at(node.label).at(site);
            for (unsigned i = 0; i < states; ++i)
                dp[u][i] = (mask & (1u << i)) ? 0 : impossible;
            continue;
        }
        for (unsigned i = 0; i < states; ++i) {
            for (auto c : node.children) {
                int best = impossible;
                for (unsigned j = 0; j < states; ++j)
                    best = std::min(best, dp[c][j] + (i != j));
                dp[u][i] += best;
            }
        }
    }
    const auto& row = dp[t.root];
    return *std::min_element(row.begin(), row.begin() + states);
}

void example(std::string_view input, const std::string& rows, std::string_view fasta,
             std::string_view type, int threshold, Counts want, std::string_view output = {}) {
    auto t = aioi::parse_newick(input, false);
    const auto mapping = aioi::parse_mapping("gene\tspecies\n" + rows);
    const auto aln = aioi::parse_fasta(fasta, type);
    Shapes keys;
    auto edges = centers(t);
    std::size_t checked = 0;
    fitch_sites(t, inspect(t, mapping, keys), aln, edges, [&](Edge& e, std::size_t j, Costs cost) {
        const int base = parsimony(t, aln, j);
        for (unsigned k : {0u, 1u}) {
            auto alternative = t;
            aioi::apply_nni(alternative, {e.v, k});
            require(cost[1+k] - cost[0] == parsimony(alternative, aln, j) - base,
                    "Per-site NNI difference disagrees with full parsimony");
            ++checked;
        }
    });
    require(checked == 2 * want.centers * aln.sites, "Missing site or center");
    const auto got = make_start(t, mapping, aln, threshold);
    require(got.centers == want.centers && got.candidates == want.candidates &&
            got.swaps == want.swaps, "Unexpected candidate or swap count");

    // Reparse both in output order so IDs are comparable even after a swap.
    const auto actual = aioi::parse_newick(newick(t), false);
    const auto expected = aioi::parse_newick(output.empty() ? input : output, false);
    require(actual.nodes.size() == expected.nodes.size(), "Tree size changed");
    for (NodeId i = 0; i < actual.nodes.size(); ++i) {
        const auto& a = actual.nodes[i];
        const auto& b = expected.nodes[i];
        require(a.label == b.label && a.length == b.length && a.children == b.children,
                "Unexpected Newick tree");
    }
}

void self_test() {
    // Inclusive upper edge bound and gain 8, quoted IDs, root length, missing sets.
    example("[&R] ((('a''x':.125,b:.25)'v one':1e-6,c:.375)p:0,d:.5)'r''oot':.875;",
            "a'x\tS\nb\tT\nc\tS\nd\tU\n",
            ">c\nCCCCCCCCN-W\n>a'x note\nAAAAAAAAR-M\n>b\nCCCCCCCCY-H\n>d\nAAAAAAAA?-V\n",
            "dna", 8, {1,1,1},
            "(((c:.375,b:.25)'v one':.01,'a''x':.125)p:0,d:.5)'r''oot':.875;");

    // Only the last column, in a partial second block, supports sending b out.
    const auto quartet = "(((a:1,b:2)v:0,c:3)p:4,d:5);";
    const auto map = "a\tU\nb\tS\nc\tS\nd\tT\n";
    const std::string gap(58, '-');
    const auto aa = ">a\nBZJX-?" + gap + "V\n>b\nDQIX?-" + gap + "W\n>c\n------" +
                    gap + "V\n>d\n------" + gap + "W\n";
    example(quartet, map, aa, "aa", 1, {1,1,1}, "(((a:1,c:3)v:.01,b:2)p:4,d:5);");
    example(quartet, map, aa, "aa", 8, {1,0,0});
    example(quartet, map, ">a\nBJ\n>b\nZZ\n>c\nNI\n>d\nQE\n", "aa", 1, {1,1,1},
            "(((a:1,c:3)v:.01,b:2)p:4,d:5);");
    example(quartet, map, ">a\nR\n>b\nY\n>c\nG\n>d\nC\n", "dna", 1, {1,1,1},
            "(((a:1,c:3)v:.01,b:2)p:4,d:5);");
    // A tie, then an ineligible winner with a weaker eligible improvement.
    example(quartet, map, ">a\nAA\n>b\nCC\n>c\nCA\n>d\nAC\n", "dna", 1, {1,0,0});
    example(quartet, map, ">a\nAAA\n>b\nCCC\n>c\nCCA\n>d\nAAC\n", "dna", 1, {1,0,0});
    example("((a:1,b:2):0,(c:3,d:4):0);", map, aa, "aa", 1, {0,0,0});
    example("(((a:1,b:2):1.01e-6,c:3):0,d:4);", map, aa, "aa", 1, {0,0,0});

    // Incident centers L and U. Resolve by gain, then margin, then preorder.
    const auto ladder = "((((a:1,b:2)L:0,c:3)U:0,d:4)P:5,e:6);";
    const auto rows = "a\tS\nb\tT\nc\tS\nd\tS\ne\tU\n";
    const auto lower = "((((c:3,b:2)L:.01,a:1)U:0,d:4)P:5,e:6);";
    example(ladder, rows, ">a\nAAAAAAA\n>b\nCCAAAAA\n>c\nCCCCCAA\n>d\nAAAAACC\n>e\nAACCCCC\n",
            "dna", 1, {2,2,1}, lower);
    example(ladder, rows, ">a\nAAAA\n>b\nCCAA\n>c\nCCCC\n>d\nAACA\n>e\nAACC\n",
            "dna", 1, {2,2,1}, lower);
    example(ladder, rows, ">a\nAA\n>b\nCA\n>c\nCC\n>d\nAA\n>e\nAC\n",
            "dna", 1, {2,2,1}, "((((a:1,b:2)L:0,d:4)U:.01,c:3)P:5,e:6);");

    // P moves intact at the upper center, then hosts the lower swap. P and
    // S match after reversing child order. Merely matching species counts fails.
    const auto nested = "(((((a:1,b:2)L:0,c:3)P:4,d:5)U:0,(g:9,(f:7,e:6)M:8)S:10)Q:11,h:12)R;";
    const auto dna = ">a\nA\n>b\nC\n>c\nC\n>d\nA\n>e\nA\n>f\nA\n>g\nA\n>h\nC\n";
    example(nested, "a\tX\nb\tY\nc\tX\nd\tZ\ne\tX\nf\tY\ng\tX\nh\tZ\n", dna,
            "dna", 1, {2,2,2},
            "((((g:9,(f:7,e:6)M:8)S:10,d:5)U:.01,((c:3,b:2)L:.01,a:1)P:4)Q:11,h:12)R;");
    example(nested, "a\tX\nb\tY\nc\tX\nd\tZ\ne\tX\nf\tX\ng\tY\nh\tZ\n", dna,
            "dna", 1, {2,1,1},
            "(((((c:3,b:2)L:.01,a:1)P:4,d:5)U:0,(g:9,(f:7,e:6)M:8)S:10)Q:11,h:12)R;");
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string_view(argv[1]) == "--self-test") {
            self_test();
            std::cerr << "experimental Fitch self-test passed\n";
            return 0;
        }
        if (argc != 6)
            aioi::unsupported("usage: neutral_fitch_start gene.nwk mapping.tsv alignment.fa "
                              "dna|aa 1|8  or  neutral_fitch_start --self-test");
        const std::string_view type = argv[4], threshold = argv[5];
        if (type != "dna" && type != "aa") aioi::unsupported("Expected dna or aa");
        if (threshold != "1" && threshold != "8") aioi::unsupported("Expected gain 1 or 8");

        auto tree = aioi::parse_newick(aioi::read_text(argv[1]), false);
        const auto mapping = aioi::parse_mapping(aioi::read_text(argv[2]));
        const auto aln = aioi::parse_fasta(aioi::read_text(argv[3]), type);
        const auto counts = make_start(tree, mapping, aln, threshold == "1" ? 1 : 8);
        std::cout << newick(tree) << '\n' << std::flush;
        require(std::cout.good(), "Failed to write Newick");
        std::cerr << "experimental Fitch tips=" << mapping.size() << " sites=" << aln.sites
                  << " centers=" << counts.centers << " candidates=" << counts.candidates
                  << " swaps=" << counts.swaps << '\n';
        return 0;
    } catch (const aioi::Error& e) {
        std::cerr << e.what() << '\n';
        return static_cast<int>(e.code());
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
