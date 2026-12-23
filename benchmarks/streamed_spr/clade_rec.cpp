// Standalone audit. Link with aioi_core in a disposable Release build.
#include "clade_rec.hpp"
#include "aioi/search.hpp"
#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <sys/resource.h>

namespace {
using namespace aioi;
using Bound = detail::CladeRecBound;
using Clock = std::chrono::steady_clock;
using std::size_t;
constexpr size_t limit = 64;
constexpr DtlParameters dna{1.84687, 0., 1.1681}, aa{2.20077, 0., 1.564};

void check(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
size_t number(std::string_view s) {
    size_t x = 0;
    const auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), x);
    check(ec == std::errc{} && end == s.data() + s.size(), "Expected an unsigned integer");
    return x;
}
double seconds(Clock::time_point start) {
    return std::chrono::duration<double>(Clock::now() - start).count();
}
double peak_mib() {
    rusage usage{};
    check(getrusage(RUSAGE_SELF, &usage) == 0, "getrusage failed");
#ifdef __APPLE__
    return static_cast<double>(usage.ru_maxrss) / 1048576.;
#else
    return static_cast<double>(usage.ru_maxrss) / 1024.;
#endif
}

struct Input {
    Tree gene, species;
    std::map<std::string,std::string> mapping;
    QualityResult quality;
    void prepare() {
        for (const auto& name : species.leaf_labels()) quality.species[name].detection = 1.;
        check(!gene.unrooted && gene.leaf_labels().size() == mapping.size(), "Invalid rooted family");
        for (const auto& name : gene.leaf_labels())
            check(quality.species.contains(mapping.at(name)), "Unknown mapped species");
    }
};

Input load(const std::filesystem::path& dir) {
    Input x;
    x.gene = parse_newick(read_text(dir / "start.nwk"), false);
    x.species = parse_newick(read_text(dir / "species.nwk"), true);
    x.mapping = parse_mapping(read_text(dir / "mapping.tsv"));
    x.prepare();
    return x;
}

// Work in cursor order. Split on holes and excluded edges. Within each run,
// take the largest complete subtree ending at the rightmost remaining edge,
// or leave that edge ungrouped. Postorder intervals are nested or disjoint.
struct Partition {
    const Tree& tree;
    std::vector<size_t> begin, rank;
    explicit Partition(const Tree& t) : tree(t), begin(t.nodes.size()), rank(t.nodes.size()) {
        size_t j = 0;
        for (auto v : postorder(t)) {
            const auto& c = t.nodes[v].children;
            rank[v] = j++;
            begin[v] = c.empty() ? rank[v] : begin[c.front()];
        }
    }
    bool eligible(NodeId cut, NodeId v) const {
        const auto& nodes = tree.nodes;
        const auto p = nodes[cut].parent.value();
        const auto g = nodes[p].parent.value();
        const auto& c = nodes[p].children;
        const auto sibling = c[c[0] == cut ? 1 : 0];
        return (rank[cut] < begin[v] || rank[v] < begin[cut]) &&
               v != sibling && nodes[v].parent != sibling && nodes[v].parent != g;
    }
    std::vector<size_t> groups(NodeId cut, const std::vector<NodeId>& targets) const {
        std::vector<size_t> sizes(targets.size());
        size_t first = 0;
        while (first < targets.size()) {
            if (!eligible(cut, targets[first])) {
                ++first;
                continue;
            }
            size_t end = first + 1;
            while (end < targets.size() && eligible(cut, targets[end]) &&
                   rank[targets[end]] == rank[targets[end-1]] + 1) ++end;
            for (auto i = end; i > first;) {
                const auto v = targets[i-1];
                const auto size = rank[v] + 1 - begin[v];
                if (size >= 3 && size <= limit && size <= i - first) {
                    i -= size;
                    check(rank[targets[i]] == begin[v], "Incomplete group");
                    sizes[i] = size;
                } else --i;
            }
            first = end;
        }
        return sizes;
    }
};

struct Totals {
    size_t compared = 0, finite = 0, violations = 0;
};
struct Range {
    size_t n = 0;
    double low = INFINITY, high = -INFINITY, sum = 0;
    void add(double x) {
        check(std::isfinite(x), "Nonfinite slack");
        ++n;
        low = std::min(low, x);
        high = std::max(high, x);
        sum += x;
    }
    double mean() const { return sum / static_cast<double>(n); }
};

void compare(Totals& totals, size_t ordinal, NodeId cut, NodeId target,
             NodeId group, double upper, double exact) {
    if (!(upper >= exact)) {
        if (++totals.violations <= 10)
            std::cerr << std::setprecision(17) << "violation ordinal=" << ordinal << " cut=" << cut
                      << " target=" << target << " group=" << group
                      << " upper=" << upper << " exact=" << exact << '\n';
    }
}

double audit(Totals& totals, std::string_view name, const Input& x, DtlParameters rates,
           size_t offset, size_t count, bool test_singles = false) {
    const auto start = Clock::now();
    SprCandidates groups(x.gene), exact_cursor(x.gene);
    const auto total = groups.unrestricted_size();
    check(total && count && offset <= *total && count <= *total - offset, "Window outside SPR stream");
    check(groups.skip_deferred(offset) == offset, "Failed to seek deferred cursor");
    if (test_singles) {
        for (size_t i = 0; i < offset; ++i) check(exact_cursor.next(), "Failed to seek by iteration");
    } else check(exact_cursor.skip_deferred(offset) == offset, "Failed to seek exact cursor");
    const Partition partition(x.gene);
    const double seek = seconds(start);
    auto t = Clock::now();
    Bound bound(x.gene, x.species, x.quality, x.mapping, rates);
    const double setup = seconds(t);
    t = Clock::now();
    UndatedDtl exact(x.species, x.quality, x.mapping, rates);
    const double baseline = exact.evaluate(x.gene, 0).log_likelihood;
    check(std::isfinite(baseline), "Nonfinite baseline");
    const double exact_setup = seconds(t);
    std::optional<UndatedDtl> dense;
    if (test_singles) dense.emplace(x.species, x.quality, x.mapping, rates, "uniform", true, false, false);

    size_t loaded = 0, scored = 0, cuts = 0, queries = 0, compared = 0, largest = 0;
    size_t singles = 0, tight = 0, hits = 0;
    Range slack, group_slack, singleton_slack, dense_difference;
    double query_time = 0, exact_time = 0;
    std::vector<NodeId> targets;
    std::optional<SprMove> pending;
    auto advance = [&] {
        pending.reset();
        if (loaded == count) return;
        check(groups.next_deferred(), "Short group stream");
        pending = groups.move();
        ++loaded;
    };
    advance();
    while (pending) {
        const auto cut = pending->pruned;
        ++cuts;
        targets.clear();
        do {
            targets.push_back(pending->target);
            advance();
        } while (pending && pending->pruned == cut);
        const auto sizes = partition.groups(cut, targets);
        size_t end = 0;
        double upper = INFINITY, best = -INFINITY;
        for (size_t i = 0; i < targets.size(); ++i) {
            if (sizes[i]) {
                check(i >= end, "Overlapping groups");
                end = i + sizes[i];
                largest = std::max(largest, sizes[i]);
                ++queries;
                best = -INFINITY;
                const auto before = bound.cache_hits();
                t = Clock::now();
                upper = bound.upper(cut, targets[end-1]);
                query_time += seconds(t);
                hits += bound.cache_hits() - before;
                check(std::isfinite(upper) || upper == INFINITY, "Invalid bound");
            }
            check(exact_cursor.next(), "Short exact stream");
            const auto m = exact_cursor.move();
            check(m.pruned == cut && m.target == targets[i], "Exact and deferred cursor disagree");
            const auto view = exact_cursor.view();
            t = Clock::now();
            const double value = exact.evaluate(view, 0).log_likelihood;
            exact_time += seconds(t);
            check(std::isfinite(value), "Nonfinite production score");
            if (i < end) {
                ++compared;
                if (std::isfinite(upper)) {
                    compare(totals, offset + scored, cut, m.target, targets[end-1], upper, value);
                    slack.add(upper - value);
                    best = std::max(best, value);
                    if (i + 1 == end) {
                        group_slack.add(upper - best);
                        if (upper - best <= 2 * bound.rounding_pad()) ++tight;
                    }
                }
            }
            if (test_singles) {
                const double reference = dense->evaluate(exact_cursor.tree(), 0).log_likelihood;
                dense_difference.add(std::abs(reference - value));
                if (i < end) compare(totals, offset + scored, cut, m.target, targets[end-1], upper, reference);
                const bool valid = partition.eligible(cut, m.target);
                check(valid == bound.eligible(cut, m.target), "Eligibility disagreement");
                if (!valid) {
                    check(bound.upper(cut, m.target) == INFINITY, "Unsafe local edge accepted");
                } else if (x.gene.nodes[m.target].leaf()) {
                    const auto single = bound.upper(cut, m.target);
                    check(std::isfinite(single), "Unexpected singleton exemption");
                    compare(totals, offset + scored, cut, m.target, m.target, single, value);
                    compare(totals, offset + scored, cut, m.target, m.target, single, reference);
                    singleton_slack.add(single - value);
                    ++singles;
                }
            }
            ++scored;
        }
    }
    check(scored == count && loaded == count, "Wrong number of exact positions");
    check(slack.n && group_slack.n, "No complete finite groups in this window");
    if (test_singles) {
        check(singles && singleton_slack.high <= 2 * bound.rounding_pad(), "Loose singleton bound");
        check(compared == slack.n, "Unexpected generated group exemption");
    }
    totals.compared += compared;
    totals.finite += slack.n;
    std::cout << std::setprecision(10)
              << "case=" << name << " tips=" << x.mapping.size() << " species=" << x.quality.species.size()
              << " D=" << rates.duplication << " T=0 L=" << rates.loss << " eta=0"
              << " legal=" << *total << " offset=" << offset << " exact=" << scored
              << " cuts=" << cuts << " groups=" << queries << " max_size=" << largest
              << " cache_hits=" << hits << " grouped=" << compared << " finite=" << slack.n
              << " ungrouped=" << scored - compared << " baseline=" << baseline << '\n'
              << "pad_max=" << bound.rounding_pad() << " position_slack_min_mean_max="
              << slack.low << ',' << slack.mean() << ',' << slack.high
              << " group_slack_min_mean_max=" << group_slack.low << ',' << group_slack.mean() << ','
              << group_slack.high << " within_2pad=" << tight << '/' << group_slack.n;
    if (test_singles)
        std::cout << " singletons=" << singles << " singleton_max=" << singleton_slack.high
                  << " dense_max_abs_diff=" << dense_difference.high;
    std::cout << "\nseek_s=" << seek << " setup_s=" << setup << " query_s=" << query_time
              << " exact_setup_warm_s=" << exact_setup << " exact_s=" << exact_time
              << " wall_s=" << seconds(start) << " peak_MiB=" << peak_mib() << '\n';
    return group_slack.high;
}

// Arbitrary node IDs, including a root in the middle of the storage.
void shuffle_ids(Tree& tree, std::mt19937& rng) {
    std::vector<NodeId> map(tree.nodes.size());
    std::iota(map.begin(), map.end(), NodeId{0});
    std::shuffle(map.begin(), map.end(), rng);
    auto old = tree.nodes;
    tree.root = map[tree.root];
    for (NodeId i = 0; i < old.size(); ++i) {
        auto& node = tree.nodes[map[i]];
        node = std::move(old[i]);
        if (node.parent) node.parent = map[*node.parent];
        for (auto& c : node.children) c = map[c];
    }
}

Input generated(size_t count, size_t species, size_t used, bool ladder, bool clustered) {
    Input x;
    auto tree = [](auto&& self, char prefix, size_t start, size_t n, bool comb) -> std::string {
        if (n == 1) return prefix + std::to_string(start);
        const size_t a = comb ? 1 : n / 2;
        return "(" + self(self, prefix, start, a, comb) + "," +
                     self(self, prefix, start+a, n-a, comb) + ")";
    };
    x.gene = parse_newick(tree(tree, 'g', 0, count, ladder) + ";", false);
    x.species = parse_newick(tree(tree, 's', 0, species, ladder) + ";", true);
    for (size_t i = 0; i < count; ++i) {
        const size_t id = clustered ? i * used / count : (7*i + 3) % used;
        x.mapping["g" + std::to_string(i)] = "s" + std::to_string(id);
    }
    std::mt19937 rng(1917);
    shuffle_ids(x.gene, rng);
    shuffle_ids(x.species, rng);
    x.prepare();
    return x;
}

void guards() {
    auto x = generated(16, 4, 4, false, true);
    const auto order = postorder(x.gene);
    const auto cut = order.front(), target = order[order.size()-3];
    auto query = [&](DtlParameters rates) {
        return Bound(x.gene, x.species, x.quality, x.mapping, rates).upper(cut, target);
    };
    Bound bound(x.gene, x.species, x.quality, x.mapping, dna);
    check(std::isfinite(bound.upper(cut, target)), "Bad positive control");
    for (auto v : {cut, *x.gene.nodes[cut].parent, order[1], order[5], x.gene.root, order.size()})
        check(bound.upper(cut, v) == INFINITY, "Invalid target accepted");
    for (auto u : {x.gene.root, x.gene.nodes[x.gene.root].children[0], order.size()})
        check(bound.upper(u, target) == INFINITY, "Invalid cut accepted");
    for (auto p : {DtlParameters{1, .1, 1}, {0.1, 0, 0}, {3, 0, 1}, {NAN, 0, 1}, {1, 0, 1e-100}})
        check(query(p) == INFINITY, "Invalid or unsafe rate accepted");
    x.quality.species.begin()->second.detection = .9;
    check(query(dna) == INFINITY, "Partial detection accepted");
    x.quality.species.begin()->second.detection = 1;
    x.mapping.erase(x.mapping.begin());
    check(query(aa) == INFINITY, "Incomplete mapping accepted");
    auto extreme = generated(24, 20, 20, true, true);
    Bound unsafe(extreme.gene, extreme.species, extreme.quality, extreme.mapping, {.1, 0., 1e-12});
    const auto deep = postorder(extreme.gene);
    check(unsafe.upper(deep[2], deep[13]) == INFINITY, "Unsafe state range accepted");
}

// With no duplication, use a legal SPR result as the species topology.
// The input tree itself has zero mass. Exactly one placement restores it.
void zero_duplication() {
    auto x = generated(16, 16, 16, false, true);
    const auto order = postorder(x.gene);
    const auto cut = order[0], target = order[16], group = order[17];
    x.species = x.gene;
    apply_spr(x.species, {cut, target});
    for (auto& [tip, mapped] : x.mapping) mapped = tip;
    x.quality = {};
    x.prepare();
    const DtlParameters rates{0., 0., .37};
    Bound bound(x.gene, x.species, x.quality, x.mapping, rates);
    UndatedDtl exact(x.species, x.quality, x.mapping, rates);
    check(exact.evaluate(x.gene, 0).log_likelihood == -INFINITY, "Unexpected positive D=0 baseline");
    const auto value = exact.evaluate(x.species, 0).log_likelihood;
    const auto upper = bound.upper(cut, group);
    check(std::isfinite(value) && std::isfinite(upper) && upper >= value &&
          upper - value <= 2 * bound.rounding_pad(), "Speciation-only rescue failed");
}

void self_test(Totals& totals) {
    guards();
    zero_duplication();
    auto full = [&](const char* name, Input x, DtlParameters rates) {
        return audit(totals, name, x, rates, 0, SprCandidates(x.gene).unrestricted_size().value(), true);
    };
    // Two observed sisters and two unobserved species. Here the winning
    // graft can differ between the ancestral stem and the daughter state.
    Input competing;
    competing.gene = parse_newick("((b1,((a1,(b2,b3)),((b4,(a2,a3)),(a4,a5)))),"
                                  "((b5,b6),((a6,b7),(a7,b8))));", false);
    competing.species = parse_newick("((a,b),(c,d));", true);
    for (const auto& tip : competing.gene.leaf_labels()) competing.mapping[tip] = tip.substr(0, 1);
    competing.prepare();
    check(full("competing", competing, {2.2344, 0., 3.2}) > .001, "Competing states unexercised");
    full("mixed", generated(25, 9, 9, false, false), dna);
    full("copies", generated(40, 8, 4, false, true), aa);
    full("one-observed", generated(23, 11, 1, false, false), dna);
    full("loss-ladder", generated(26, 9, 9, true, false), {.71, 0., 1e-8});
    full("high-loss", generated(30, 13, 13, false, false), {4.88, 0., 4.});
    audit(totals, "deep-copies", generated(256, 8, 4, true, true), aa, 513, 1024, true);
}
} // namespace

int main(int argc, char** argv) {
    try {
        Totals totals;
        if (argc == 2 && std::string_view(argv[1]) == "--self-test") self_test(totals);
        else {
            check(argc == 5, "Usage: probe --self-test | probe DIR dna|aa OFFSET COUNT");
            const std::string_view type(argv[2]);
            check(type == "dna" || type == "aa", "Expected dna or aa");
            audit(totals, type, load(argv[1]), type == "dna" ? dna : aa, number(argv[3]), number(argv[4]));
        }
        std::cout << "AUDIT compared=" << totals.compared << " finite=" << totals.finite
                  << " violations=" << totals.violations << '\n';
        return totals.violations || !totals.finite || totals.finite > totals.compared ? 1 : 0;
    } catch (const std::exception& e) {
        std::cerr << "probe failed: " << e.what() << '\n';
        return 1;
    }
}
