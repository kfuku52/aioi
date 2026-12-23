// Positive-transfer DTLX screening columns only. No profile or pruning decisions.
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cfenv>
#include <charconv>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <future>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <limits>
#include <set>
#include <stdexcept>

namespace {
using namespace aioi;
using detail::monotonic_seconds;
using Scores = std::vector<double>;
using Batch = std::vector<RootCandidates>;
constexpr unsigned trees = 6;
constexpr std::size_t MiB = 1024 * 1024;
#ifdef __APPLE__
constexpr std::size_t limit = 6 * 1024 * MiB;
#else
constexpr std::size_t limit = 18 * 1024 * MiB;
#endif

void check(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}

struct Input {
    Tree species, gene;
    std::map<std::string, std::string> mapping;
    QualityResult quality;
    DtlParameters rates{.1, .1, .2};
};

std::string read(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    check(bool(in) && std::filesystem::file_size(path) <= 2 * MiB, "Missing or oversized input");
    return {std::istreambuf_iterator<char>(in), {}};
}

std::string balanced(unsigned i, unsigned end) {
    if (i + 1 == end) return "g" + std::to_string(i);
    const auto mid = (i + end) / 2;
    return "(" + balanced(i, mid) + "," + balanced(mid, end) + ")";
}

Input load(const std::string& path, unsigned tips, double transfer) {
    Input in;
    if (tips) {
        in.species = parse_newick(balanced(0, 256) + ";", true);
        in.gene = parse_newick(balanced(0, tips) + ";", false);
        for (unsigned i = 0; i < tips; ++i)
            in.mapping["g" + std::to_string(i)] = "g" + std::to_string((37*i + 13*(i/256)) % 256);
    } else {
        in.species = parse_newick(read(path + "/species.nwk"), true);
        in.gene = parse_newick(read(path + "/start.nwk"), false);
        in.mapping = parse_mapping(read(path + "/mapping.tsv"));
        check(in.mapping.size() == 10000 && in.species.nodes.size() == 1999, "Expected 10k/1k fixture");
    }
    for (const auto& label : in.species.leaf_labels()) in.quality.species[label].detection = 1.;
    in.rates.transfer = transfer;
    return in;
}

bool valid_taxa(const Input& in, const Tree& tree) {
    const auto labels = tree.leaf_labels();
    if (tree.unrooted || labels.size() != in.mapping.size() ||
        std::set<std::string>(labels.begin(), labels.end()).size() != labels.size()) return false;
    for (const auto& label : labels) {
        auto it = in.mapping.find(label);
        if (it == in.mapping.end() || !in.quality.species.contains(it->second)) return false;
    }
    return true;
}

// Freeze adjacency and edge order for both arms. Each NNI is relative to the input.
Batch proposals(const Input& in) {
    Batch batch;
    batch.reserve(trees);
    std::set<std::string> keys;
    auto add = [&](const Tree& t) {
        check(valid_taxa(in, t), "Taxa or mapping changed");
        check(keys.insert(RootCandidates::topology_key(t)).second, "Repeated unrooted topology");
        batch.emplace_back(t);
        check(batch.back().size() == 2*in.mapping.size()-3, "Unexpected root inventory");
    };
    add(in.gene);
    NniCandidates nni(in.gene);
    const unsigned stride = in.mapping.size() < 128 ? 19 : 59;
    for (unsigned i = 0; batch.size() < trees; ++i) {
        check(nni.next(), "Too few edits");
        if (i % stride == 0) add(nni.tree());
    }
    return batch;
}

// Select approximately equally spaced indices from the actual 32 production knots.
double knot(unsigned k, unsigned columns) {
    const unsigned i = columns == 1 ? 15 : (31*k + (columns-1)/2)/(columns-1);
    return std::clamp(.5 - .5*std::cos(static_cast<double>(i)*std::acos(-1.)/31), 1e-5, 1.-1e-5);
}

bool identical(const Scores& a, const Scores& b) {
    return a.size() == b.size() && !a.empty() &&
           std::memcmp(a.data(), b.data(), a.size()*sizeof(double)) == 0;
}

std::string digest(const Scores& scores) {
    std::string bytes;
    bytes.reserve(8*scores.size());
    for (double x : scores) {
        const auto bits = std::bit_cast<std::uint64_t>(x);
        for (unsigned j = 0; j < 8; ++j) bytes.push_back(static_cast<char>(bits >> (8*j)));
    }
    return sha256(bytes);
}

struct Table {
    Scores scores;
    std::size_t hits = 0, joins = 0, retained = 0;
    double seconds = 0;
};
struct Run {
    std::vector<std::array<Table, trees>> columns;
    std::array<double, trees> phase{};
    double wall = 0, cpu = 0;
};

// Reserve the full native transient ceiling, memo rows and a lane allowance
// for observations, solver storage and allocator overhead. Shared space covers
// input, cursors and two full score cubes even at 32 x 6 x 19997.
bool admitted(std::size_t roots, unsigned columns, unsigned width, std::size_t allowance,
              std::size_t bytes = limit) {
    return roots && roots <= 19997 && columns && columns <= 32 && width && width <= 8 &&
           width <= columns && allowance / 64 / trees >= roots &&
           (512ULL + width*(1536ULL + 384 + 256))*MiB <= bytes &&
           !MemoryBudget::current() && !detail::CpuBudget::snapshot() &&
           std::fegetround() == FE_TONEAREST;
}

std::size_t cold_joins(std::size_t roots) {
    // Each nonterminal direction feeds a root. Across an internal edge it
    // also feeds two outgoing messages at the opposite end.
    // Each use adds two pairs of raw joins to the base join per output.
    const auto tips = (roots+3)/2;
    const auto internal = 3*(tips-2);
    return roots + internal + 4*(internal + 4*(tips-3));
}

// A window is owned exclusively by one (batch, rate generation, knot). No
// window or partial result can escape this call, including on worker failure.
Run run(const UndatedDtl& model, const Batch& batch, unsigned columns, unsigned width,
        bool hot, std::size_t allowance = std::numeric_limits<std::size_t>::max()) {
    check(batch.size() == trees && model.supports_positive_nni_workers() &&
          model.linear_solver_statistics().contraction_bound < .8, "Ineligible screening solver");
    const auto roots = batch.front().size().value_or(0);
    check(admitted(roots, columns, width, allowance), "Insufficient budget or unsupported width/FP mode");
    Run out;
    out.columns.resize(columns);
    const auto cpu = detail::process_cpu_seconds(), begin = monotonic_seconds();
    for (unsigned base = 0; base < columns; base += width) {
        const unsigned lanes = std::min(width, columns-base);
        std::vector<std::unique_ptr<UndatedDtl>> cache(lanes);
        for (unsigned t = 0; t < trees; ++t) {
            const auto start = monotonic_seconds();
            auto sample = [&](unsigned lane) {
                const auto k = base + lane;
                const double eta = knot(k, columns);
                auto& result = out.columns[k][t];
                auto& work = cache[lane];
                const auto tick = monotonic_seconds();
                if (hot && !work) work = model.positive_nni_worker();
                const auto before = hot ? work->cache_statistics() : ReconciliationCacheStatistics{};
                auto values = hot ? work->candidate_root_likelihoods(batch[t], eta, 1)
                                  : model.search_positive_root_likelihoods(batch[t], eta, 1);
                result.seconds = monotonic_seconds() - tick;
                check(values && values->size() == roots, "Interrupted or missing table");
                for (double x : *values) check(std::isfinite(x), "Nonfinite score, discard batch");
                result.scores = std::move(*values);
                result.joins = cold_joins(roots);
                if (hot) {
                    const auto after = work->cache_statistics();
                    result.hits = after.subtree_hits - before.subtree_hits;
                    result.joins = after.joins - before.joins;
                    result.retained = work->working_memory_bytes();
                    check(result.retained <= 640*MiB, "Worker exceeded retention allowance");
                }
            };
            std::vector<std::future<void>> pending;
            for (unsigned lane = 1; lane < lanes; ++lane)
                pending.push_back(std::async(std::launch::async, sample, lane));
            sample(0);
            for (auto& task : pending) task.get();
            out.phase[t] += monotonic_seconds() - start;
            check(process_peak_bytes() < limit, "Peak RSS over limit");
        }
    }
    out.wall = monotonic_seconds() - begin;
    out.cpu = detail::process_cpu_seconds() - cpu;
    return out;
}

void compare(const Run& a, const Run& b) {
    check(a.columns.size() == b.columns.size(), "Missing column");
    for (unsigned k = 0; k < a.columns.size(); ++k)
        for (unsigned t = 0; t < trees; ++t)
            if (!identical(a.columns[k][t].scores, b.columns[k][t].scores))
                throw std::runtime_error("Score mismatch at column " + std::to_string(k) +
                                         " tree " + std::to_string(t));
}

void report(const Run& run, int rep, bool hot) {
    const auto mode = hot ? "hot" : "cold";
    std::size_t total = 0, hits = 0, joins = 0;
    for (unsigned k = 0; k < run.columns.size(); ++k) {
        for (unsigned t = 0; t < trees; ++t) {
            const auto& row = run.columns[k][t];
            const auto& v = row.scores;
            const auto best = std::max_element(v.begin(), v.end());
            std::cout << "table\t" << rep << '\t' << mode << '\t' << k << '\t' << knot(k, static_cast<unsigned>(run.columns.size()))
                      << '\t' << t << '\t' << v.size() << '\t' << digest(v) << '\t' << 1+(best-v.begin())
                      << '\t' << *best << '\t' << row.seconds << '\t' << row.hits << '\t' << row.joins
                      << '\t' << row.retained << '\n';
            total += v.size();
            hits += row.hits;
            joins += row.joins;
        }
    }
    std::cout << "summary\t" << rep << '\t' << mode << '\t' << total << '\t' << hits << '\t' << joins
              << '\t' << run.wall << '\t' << run.cpu << '\t' << process_peak_bytes();
    for (double phase : run.phase) std::cout << '\t' << phase;
    std::cout << std::endl;
}

double step_clock() {
    static double time = 0.;
    return time++;
}

void controls(const Input& in, const Batch& batch, const UndatedDtl& model) {
    const auto& first = batch[0];
    const auto roots = *first.size();
    const auto budget = roots*trees*64;
    check(admitted(roots, 32, 1, budget) && !admitted(roots, 32, 1, budget-1) &&
          !admitted(roots, 32, 1, budget, 2688*MiB - 1), "Admission boundary failed");
    {
        MemoryPlan plan{};
        plan.limit = limit;
        MemoryBudget guard(plan);
        check(!admitted(roots, 3, 2, budget) && !model.supports_positive_nni_workers(),
              "Memory guard bypassed");
    }
    check(std::fesetround(FE_DOWNWARD) == 0, "Cannot change rounding");
    const bool unsafe = admitted(roots, 3, 2, budget);
    check(std::fesetround(FE_TONEAREST) == 0 && !unsafe, "Rounding guard failed");

    const double eta = knot(1, 3);
    Scores baseline;
    {
        TimingSession timing(true);
        auto values = model.search_positive_root_likelihoods(first, eta, 1);
        check(values && timing.counters()[static_cast<std::size_t>(TimingCounter::dtl_joins)] ==
              cold_joins(roots), "Cold work accounting changed");
        baseline = std::move(*values);
    }
    auto verify = [&](UndatedDtl& worker, const RootCandidates& rc, double e) {
        auto cold = worker.search_positive_root_likelihoods(rc, e, 1);
        auto hot = worker.candidate_root_likelihoods(rc, e, 1);
        check(cold && hot && identical(*cold, *hot), "Stale direction");
        return std::move(*hot);
    };
    auto worker = model.positive_nni_worker();
    verify(*worker, first, eta);
    auto edit = in.gene;
    for (auto& node : edit.nodes) if (!node.leaf()) std::swap(node.children[0], node.children[1]);
    const auto old = worker->cache_statistics().subtree_hits;
    verify(*worker, RootCandidates(edit), eta);
    check(worker->cache_statistics().subtree_hits - old < 3*(in.mapping.size()-2),
          "Child order incorrectly ignored");
    for (auto& node : edit.nodes) {
        if (node.label == "g2") node.label = "g49";
        else if (node.label == "g49") node.label = "g2";
    }
    check(!identical(verify(*worker, RootCandidates(edit), eta), baseline), "Tip swap ineffective");
    for (auto& node : edit.nodes) if (node.label == "g2") node.label = "absent";
    check(!valid_taxa(in, edit), "Unknown taxon accepted");
    SprCandidates spr(in.gene, 4);
    check(spr.next(), "No SPR");
    verify(*worker, RootCandidates(spr.tree()), eta);
    for (double e : {std::nextafter(eta, 1.), .2, 1., eta}) {
        const auto old_hits = worker->cache_statistics().subtree_hits;
        verify(*worker, first, e);
        check(worker->cache_statistics().subtree_hits == old_hits, "Wrong eta hit");
    }
    for (unsigned i = 0; i < 5; ++i) {
        auto changed = in;
        if (i == 0) changed.rates.duplication *= .8;
        if (i == 1) changed.rates.transfer *= .8;
        if (i == 2) changed.rates.loss *= .8;
        if (i == 3) changed.quality.species.at("g0").detection = .83;
        if (i == 4) std::swap(changed.mapping.at("g2"), changed.mapping.at("g49"));
        UndatedDtl different(changed.species, changed.quality, changed.mapping, changed.rates);
        auto fresh = different.positive_nni_worker();
        check(!identical(verify(*fresh, first, eta), baseline) &&
              !fresh->cache_statistics().subtree_hits, "Model invalidation failed");
        verify(*fresh, batch[1], eta);
    }
    // Force a timeout after some directions have been published. Discard
    // the whole worker, then rebuild and verify the complete ordered table.
    auto partial = model.positive_nni_worker();
    {
        detail::CpuBudget timer({}, step_clock, 3.5, step_clock);
        check(!partial->candidate_root_likelihoods(first, eta, 1) &&
              partial->cache_statistics().joins > 0, "Missing partial-work guard");
    }
    partial.reset();
    auto retry = model.positive_nni_worker();
    check(identical(verify(*retry, first, eta), baseline), "Failed clean retry");
}

int self_test() {
    const auto in = load("", 64, .1);
    const auto batch = proposals(in);
    const UndatedDtl model(in.species, in.quality, in.mapping, in.rates);
    const auto cold = run(model, batch, 3, 2, false);
    const auto hot = run(model, batch, 3, 2, true);
    compare(cold, hot);
    compare(cold, run(model, batch, 3, 1, true));
    for (const auto& col : hot.columns) {
        check(!col[0].hits, "Unexpected cold hits");
        for (unsigned t = 1; t < trees; ++t)
            check(col[t].hits && col[t].joins < cold_joins(col[t].scores.size()) &&
                  !identical(col[t].scores, col[0].scores), "Missing edit or reuse");
    }
    controls(in, batch, model);
    report(cold, 1, false);
    report(hot, 1, true);
    std::cout << "PASS\tself-test\n";
    return 0;
}

unsigned number(std::string_view arg, unsigned low, unsigned high) {
    unsigned n;
    auto [ptr, ec] = std::from_chars(arg.data(), arg.data()+arg.size(), n);
    check(ec == std::errc{} && ptr == arg.data()+arg.size() && low <= n && n <= high,
          "Integer argument out of range");
    return n;
}
} // namespace

int main(int argc, char** argv) try {
    std::cout << std::setprecision(17);
    if (argc == 2 && std::string_view(argv[1]) == "--self-test") return self_test();
    if (argc != 8 || std::string_view(argv[1]).starts_with("--")) {
        std::cerr << "usage: probe --self-test | DATA|scaled T columns workers cold|hot|cold-hot|hot-cold repeats warmups\n";
        return 3;
    }
    std::size_t consumed;
    const double transfer = std::stod(argv[2], &consumed);
    check(consumed == std::strlen(argv[2]) && std::isfinite(transfer) && transfer > 0, "Expected positive T");
    const auto columns = number(argv[3], 1, 32), width = number(argv[4], 1, 8);
    const std::string_view mode(argv[5]);
    const bool paired = mode == "cold-hot" || mode == "hot-cold";
    if (!paired && mode != "cold" && mode != "hot") {
        std::cerr << "Unsupported mode\n";
        return 3;
    }
    const int repeats = static_cast<int>(number(argv[6], 1, 100));
    const int warmups = static_cast<int>(number(argv[7], 0, 100));
    const auto start = monotonic_seconds();
    const auto in = load(argv[1], std::string_view(argv[1]) == "scaled" ? 320 : 0, transfer);
    const auto batch = proposals(in);
    const UndatedDtl model(in.species, in.quality, in.mapping, in.rates);
    std::cout << "setup\t" << in.mapping.size() << '\t' << in.quality.species.size() << '\t' << transfer
              << '\t' << columns << '\t' << width << '\t' << model.linear_solver_statistics().contraction_bound
              << '\t' << monotonic_seconds()-start << std::endl;
    std::optional<Run> reference;
    for (int rep = 1-warmups; rep <= repeats; ++rep) {
        const bool reverse = paired && (rep > 0 ? rep-1 : rep+warmups-1)%2 != 0;
        for (unsigned arm = 0; arm < (paired ? 2u : 1u); ++arm) {
            const bool hot = mode.starts_with("hot") ^ reverse ^ (arm == 1);
            auto result = run(model, batch, columns, width, hot);
            if (reference) compare(*reference, result);
            report(result, rep, hot);
            if (!reference) reference = std::move(result);
        }
    }
    std::cout << "PASS\t" << mode << '\n';
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
