#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <atomic>
#include <cstdlib>
#include <new>
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace allocation {
thread_local bool owner = false;
thread_local bool counting = false;
thread_local std::size_t count = 0;
// A value of -1 disables injection. Only the selected thread class counts.
std::atomic<long> remaining{-1};
std::atomic<bool> on_owner{false};
} // namespace allocation
void *operator new(std::size_t bytes) {
    if (allocation::counting)
        ++allocation::count;
    if (allocation::remaining.load(std::memory_order_relaxed) >= 0 &&
        allocation::on_owner.load(std::memory_order_relaxed) == allocation::owner &&
        allocation::remaining.fetch_sub(1, std::memory_order_relaxed) == 0)
        throw std::bad_alloc();
    if (void *p = std::malloc(bytes ? bytes : 1))
        return p;
    throw std::bad_alloc();
}
void *operator new[](std::size_t bytes) { return ::operator new(bytes); }
void operator delete(void *p) noexcept { std::free(p); }
void operator delete[](void *p) noexcept { std::free(p); }
void operator delete(void *p, std::size_t) noexcept { std::free(p); }
void operator delete[](void *p, std::size_t) noexcept { std::free(p); }

namespace {
void check(bool v, const char *msg) {
    if (!v)
        throw std::runtime_error(msg);
}
double tick() {
    static double now = 0;
    return ++now;
}
bool close(double x, double y) { return x == y || std::abs(x - y) < 1e-9; }
std::string tree_text(unsigned first, unsigned last) {
    if (last - first == 1)
        return "g" + std::to_string(first);
    const unsigned middle = (first + last) / 2;
    return "(" + tree_text(first, middle) + "," + tree_text(middle, last) + ")";
}

void stream_boundaries() {
    using namespace aioi;
    const auto species = parse_newick(tree_text(0, 8) + ";", true);
    const auto genes = parse_newick(tree_text(0, 72) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = .9;
    for (unsigned i = 0; i < 72; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string((3 * i) % 8);
    UndatedDtl dtl(species, quality, mapping, {.19, .11, .23});
    allocation::owner = true;
    SprCandidates cursor(genes, 0);
    detail::SprNeighborhoodStream scores(genes, dtl, cursor, 3);
    constexpr std::size_t count = 8192 + 1217;
    for (std::size_t i = 0; i < count; ++i) {
        check(cursor.next(), "Premature end of test SPR cursor");
        if (i == 0 || i == 8192) {
            check(!scores.next(cursor.move(), 0), "An empty budget advanced the SPR stream");
            {
                detail::CpuBudget budget({}, tick, 3., tick);
                check(!scores.next(cursor.move(), count - i), "Expired refill exposed a row");
            }
            for (bool owner : {true, false, true}) {
                allocation::on_owner = owner;
                allocation::remaining = owner ? 2 : 0;
                bool failed = false;
                try {
                    static_cast<void>(scores.next(cursor.move(), count - i));
                } catch (const std::bad_alloc &) {
                    failed = true;
                }
                allocation::remaining = -1;
                check(failed, "Allocation fault missed its block");
            }
        }
        const auto value = scores.next(cursor.move(), count - i);
        check(value.has_value(), "Missing ordered score after retry");
        if (i % 193 == 0 || i == 8192 || i + 1 == count) {
            const auto ref = dtl.evaluate(cursor.view());
            check(close(value->log_likelihood, ref.log_likelihood) &&
                      close(value->log_unconditional, ref.log_unconditional) &&
                      value->log_ascertainment_correction == ref.log_ascertainment_correction,
                  "Block boundary changed the DTL score");
        }
    }
    check(scores.workers_used() > 1 && scores.workers_used() <= 3, "Unexpected worker count");
    check(cursor.next() && !scores.next(cursor.move(), 12), "Short refill must return control to full scoring");
}

void repeated_species_tips() {
    using namespace aioi;
    const auto species = parse_newick("((A,B),(C,D));", true);
    const auto genes = parse_newick("(((a:0,b:0.9),c),((d:0.3,e:0),f));", false);
    QualityResult quality;
    for (const auto &name : species.leaf_labels())
        quality.species[name].detection = .83;
    const std::map<std::string,std::string> mapping{
        {"a","A"},{"b","A"},{"c","C"},{"d","D"},{"e","D"},{"f","B"}};
    const DtlParameters rates{.19,.11,.23};
    UndatedDtl model(species,quality,mapping,rates);
    UndatedDtl dense(species,quality,mapping,rates,"uniform",true,false,false);
    const auto table = detail::SprDtlNeighborhood::make(genes, model, 4);
    std::map<std::string, NodeId> tips;
    for (const auto id : postorder(genes))
        if (genes.nodes[id].leaf())
            tips[genes.nodes[id].label] = id;
    TimingSession timing(true);
    auto check_block = [&](std::vector<SprMove> moves) {
        const auto result = table->score(moves);
        check(result.values.size() == moves.size(), "Missing repeated-species score");
        for (std::size_t i = 0; i < moves.size(); ++i) {
            auto trial = genes;
            apply_spr(trial, moves[i]);
            check(close(result.values[i], dense.evaluate(trial).log_likelihood),
                  "A sibling's DTL likelihood was reused for a different move");
        }
        return result.values;
    };
    const auto a=tips.at("a"), b=tips.at("b"), c=tips.at("c");
    const auto d=tips.at("d"), e=tips.at("e"), f=tips.at("f");
    const auto first = check_block({{a,d},{a,e},{a,f}});
    check(first[0]==first[1], "Equivalent target scores differ");
    {
        detail::CpuBudget expired(.1, tick);
        const std::array<SprMove,1> moves{{{b,d}}};
        check(table->score(moves).values.empty(), "Reused score ignored cancellation");
    }
    const auto second = check_block({{b,e},{b,d},{b,f}});
    check(first==second, "Equivalent cuts differ across refills");
    check(timing.counters()[static_cast<std::size_t>(TimingCounter::spr_sister_reuses)]==4,
          "SPR reuse did not cover both cuts and targets");
    check_block({{c,d},{c,e},{f,a},{f,b}});
    check_block({{a,e},{b,f},{c,d}});
}

void mapped_cuts() {
    using namespace aioi;
    const auto species = parse_newick("((A,B),(C,D));", true);
    const auto genes = parse_newick("((((a,b),(c,d)),((e,f),(g,h))),(i,j));", false);
    QualityResult quality;
    for (const auto& name : species.leaf_labels()) quality.species[name].detection = .89;
    const std::map<std::string, std::string> mapping{
        {"a","A"}, {"b","B"}, {"c","A"}, {"d","B"}, {"e","B"},
        {"f","A"}, {"g","B"}, {"h","A"}, {"i","C"}, {"j","C"}};
    const DtlParameters rates{.14, .13, .16};
    UndatedDtl model(species, quality, mapping, rates);
    UndatedDtl dense(species, quality, mapping, rates, "uniform", true, false, false);
    const auto table = detail::SprDtlNeighborhood::make(genes, model, 4);
    check(bool(table), "No mapped-cut test workspace");
    std::map<std::string, NodeId> ids;
    for (const auto id : postorder(genes))
        if (genes.nodes[id].leaf()) ids.emplace(genes.nodes[id].label, id);

    // The two halves coincide only after permuting children. Both
    // the removed tip and the target tip have different identifiers.
    TimingSession timing(true);
    const std::array<SprMove, 1> first{{{ids.at("a"), ids.at("e")}}};
    const std::array<SprMove, 1> mirror{{{ids.at("f"), ids.at("b")}}};
    const auto a = table->score(first);
    const auto b = table->score(mirror);
    check(a.values.size() == 1 && a.values == b.values &&
              timing.counters()[static_cast<std::size_t>(TimingCounter::spr_sister_reuses)] == 1,
          "Mapped cut with a mirrored target was not reused");

    std::vector<SprMove> moves;
    std::vector<double> reference;
    for (SprCandidates cursor(genes); cursor.next();) {
        moves.push_back(cursor.move());
        reference.push_back(dense.evaluate(cursor.view()).log_likelihood);
    }
    for (auto width : {11u, 29u}) {
        for (std::size_t i = 0; i < moves.size(); i += width) {
            const auto block = std::span<const SprMove>(moves).subspan(i, std::min<std::size_t>(width, moves.size() - i));
            const auto scored = table->score(block);
            check(scored.values.size() == block.size(), "Incomplete mapped-cut block");
            for (std::size_t j = 0; j < block.size(); ++j)
                check(close(scored.values[j], reference[i + j]), "Incorrect mapped target after refill");
        }
        std::reverse(moves.begin(), moves.end());
        std::reverse(reference.begin(), reference.end());
    }
}

void outside_replay() {
    using namespace aioi;
    const auto species = parse_newick(tree_text(0, 32) + ";", true);
    const auto genes = parse_newick(tree_text(0, 256) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = 1.;
    for (unsigned i = 0; i < 256; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string(i % 32);
    constexpr std::size_t width = 8192, count = 3 * width;
    for (const auto rates : {DtlParameters{.14, .008, .023}, DtlParameters{.38, .00018, .016}}) {
        UndatedDtl model(species, quality, mapping, rates);
        UndatedDtl dense(species, quality, mapping, rates, "uniform", true, false, false);
        SprCandidates cursor(genes);
        // An allowance of just one block on the first refill keeps the
        // ordinary traversal. All three streams receive identical blocks.
        detail::SprNeighborhoodStream plain(genes, model, cursor, 1), cached(genes, model, cursor, 1),
            parallel(genes, model, cursor, 8);
        std::size_t plain_allocations = 0, cached_allocations = 0;
        for (std::size_t i = 0; i < count; ++i) {
            check(cursor.next(), "Short outside replay cursor");
            const auto move = cursor.move();
            const auto get = [&](auto &stream, std::size_t remaining, std::size_t &allocations) {
                allocation::count = 0;
                allocation::counting = i >= width && i % width == 0;
                const auto result = stream.next(move, remaining);
                allocation::counting = false;
                allocations += allocation::count;
                return result;
            };
            const auto a = get(plain, width, plain_allocations);
            const auto b = get(cached, count - i, cached_allocations);
            const auto c = parallel.next(move, count - i);
            check(a && b && c, "Missing positive-transfer outside score");
            for (const auto *value : {&*b, &*c})
                check(a->log_likelihood == value->log_likelihood &&
                          a->log_unconditional == value->log_unconditional &&
                          a->log_ascertainment_correction == value->log_ascertainment_correction,
                      "Outside replay changed an ordered score");
            if (i % 997 == 0 || i % width == 0 || i + 1 == count)
                check(close(b->log_likelihood, dense.evaluate(cursor.view()).log_likelihood),
                      "Outside replay differs from full dense evaluation");
        }
        check(parallel.workers_used() == 8, "Outside replay did not exercise eight workers");
        check(cached_allocations < plain_allocations, "Outside replay failed to avoid solver allocations");
    }
}

void one_cut_uses_multiple_workers() {
    using namespace aioi;
    const auto species = parse_newick(tree_text(0, 8) + ";", true);
    constexpr unsigned leaves = 1100;
    const auto genes = parse_newick(tree_text(0, leaves) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = .9;
    for (unsigned i = 0; i < leaves; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string(i % 8);
    UndatedDtl model(species, quality, mapping, {.19, .11, .23});
    UndatedDtl dense(species, quality, mapping, {.19, .11, .23}, "uniform", true, false, false);
    std::vector<SprMove> moves;
    SprCandidates cursor(genes);
    while (cursor.next()) {
        const auto move = cursor.move();
        if (!moves.empty() && move.pruned != moves.front().pruned)
            break;
        moves.push_back(move);
    }
    check(moves.size() > 2048, "Test requires a broad unrestricted cut");
    const auto single = detail::SprDtlNeighborhood::make(genes, model, 1);
    const auto multi = detail::SprDtlNeighborhood::make(genes, model, 8);
    check(single && multi, "Missing unrestricted SPR score workspace");
    const auto serial = single->score(moves), parallel = multi->score(moves);
    check(parallel.workers > 1, "One large cut was scored by one worker");
    check(serial.values.size() == moves.size() && serial.values == parallel.values,
          "Splitting one large cut changed the ordered scores");
    for (const auto index : {std::size_t{0}, std::size_t{1024}, std::size_t{2048}, moves.size() - 1}) {
        auto candidate = genes;
        apply_spr(candidate, moves[index]);
        check(close(parallel.values[index], dense.evaluate(candidate).log_likelihood),
              "Split cut score differs from the dense evaluation");
    }
}
} // namespace
int main() try {
    using namespace aioi;
    const auto species = parse_newick("((A,B),(C,D));", true);
    const auto genes = parse_newick("((((a,b),(c,d)),((e,f),(g,h))),((i,j),(k,l)));", false);
    std::map<std::string, std::string> mapping;
    const std::string labels = "ABABABCDABCC";
    for (std::size_t i = 0; i < labels.size(); ++i)
        mapping.emplace(std::string(1, static_cast<char>('a' + i)), std::string(1, labels[i]));
    QualityResult quality;
    double detection = .13;
    for (auto &s : species.leaf_labels()) {
        quality.species[s].detection = detection;
        detection += .2;
    }
    size_t checked = 0;
    for (const auto params : {DtlParameters{.2, .01, .3}, DtlParameters{.001, .2, .01}, DtlParameters{0, .05, .17}})
        for (bool condition : {false, true})
            for (auto origin : {"uniform", "crown"}) {
                UndatedDtl model(species, quality, mapping, params, origin, condition);
                UndatedDtl dense(species, quality, mapping, params, origin, condition, false, false);
                const auto nni_serial = detail::SprDtlNeighborhood::score_nni(genes, model, 1);
                const auto nni_parallel = detail::SprDtlNeighborhood::score_nni(genes, model, 8);
                check(nni_serial.values.size() == genes.nodes.size() && nni_serial.values == nni_parallel.values,
                      "Transposed NNI results depend on worker count");
                check(close(nni_parallel.ascertainment, dense.evaluate(genes).log_ascertainment_correction),
                      "Transposed NNI ascertainment mismatch");
                for (NniCandidates it(genes); it.next();) {
                    const auto move = it.move();
                    check(close(nni_parallel.values[move.child][move.which], dense.evaluate(it.tree()).log_likelihood),
                          "Transposed NNI score differs from dense evaluation");
                }
                {
                    detail::CpuBudget budget(.1, tick);
                    check(detail::SprDtlNeighborhood::score_nni(genes, model, 8).values.empty(),
                          "Interrupted NNI returned partial scores");
                }
                for (unsigned radius : {0, 2, 4}) {
                    std::vector<SprMove> moves;
                    std::vector<ReconciliationScore> ordinary, reference;
                    for (SprCandidates it(genes, radius); it.next();) {
                        moves.push_back(it.move());
                        ordinary.push_back(model.evaluate(it.view()));
                        reference.push_back(dense.evaluate(it.tree()));
                    }
                    auto slice = std::span<const SprMove>(moves).subspan(1, moves.size() - 2);
                    auto single = detail::SprDtlNeighborhood::make(genes, model, 1);
                    auto multi = detail::SprDtlNeighborhood::make(genes, model, 8);
                    check(single && multi, "Missing positive-transfer workspace");
                    const auto serial = single->score(slice), parallel = multi->score(slice);
                    check(serial.values.size() == slice.size(), "Incomplete SPR results");
                    check(serial.values == parallel.values, "SPR results depend on worker count");
                    check(!detail::SprDtlNeighborhood::make(genes, dense, 1),
                          "Dense reference entered optimized scoring");
                    for (size_t i = 0; i < slice.size(); ++i) {
                        check(close(serial.values[i], ordinary[i + 1].log_likelihood) &&
                                  close(serial.values[i], reference[i + 1].log_likelihood),
                              "SPR value differs from full ordinary or dense fit");
                        check(close(serial.ascertainment, reference[i + 1].log_ascertainment_correction),
                              "Ascertainment mismatch");
                        ++checked;
                    }
                    detail::CpuBudget budget(.1, tick);
                    check(multi->score(slice).values.empty(), "Interrupted SPR returned partial results");
                }
            }
    UndatedDtl dl(species, quality, mapping, {.1, 0, .2});
    check(!detail::SprDtlNeighborhood::supports(dl) && !detail::SprDtlNeighborhood::make(genes, dl, 2),
          "Zero transfer entered the transpose scorer");
    stream_boundaries();
    outside_replay();
    repeated_species_tips();
    mapped_cuts();
    one_cut_uses_multiple_workers();
    check(checked > 1000, "Insufficient SPR placements checked");
    std::cout << checked << " signed SPR inspections\n";
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
