#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "../../src/numerics/ordered_avx.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_equivalence.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <atomic>
#include <bit>
#include <cfenv>
#include <chrono>
#include <condition_variable>
#include <cstdlib>
#include <new>
#include <cmath>
#include <iostream>
#include <limits>
#include <mutex>
#include <stdexcept>

namespace allocation {
thread_local bool owner = false;
thread_local bool counting = false;
thread_local std::size_t count = 0;
// Zero selects all allocation sizes, including in the original fault tests.
std::atomic<std::size_t> only_bytes{0};
// A value of -1 disables injection. Only the selected thread class counts.
std::atomic<long> remaining{-1};
std::atomic<bool> on_owner{false};

// Observe each thread's first lane-local allocation per refill. Thread IDs
// alone can be recycled between two launches. Configure only between calls.
struct Worker {
    static inline unsigned refill = 0;
    static inline std::atomic<unsigned> started{}, exited{}, observed{};
    static inline std::atomic<bool> timed_out{};
    static inline std::mutex mutex;
    static inline std::condition_variable ready;
    static inline bool hold = false;
    unsigned seen = 0;

    Worker() { ++started; }
    ~Worker() {
        std::lock_guard lock(mutex);
        ++exited;
        ready.notify_all();
    }
    void observe() {
        if (seen == refill)
            return;
        seen = refill;
        ++observed;
        std::unique_lock lock(mutex);
        if (!ready.wait_for(lock, std::chrono::seconds(5), [] { return !hold; }))
            timed_out = true;
    }
};
std::atomic<bool> watch{false};
} // namespace allocation
void *operator new(std::size_t bytes) {
    const auto selected = allocation::only_bytes.load(std::memory_order_relaxed);
    if (!selected || selected == bytes) {
        if (selected && !allocation::owner && allocation::watch.load(std::memory_order_relaxed)) {
            thread_local allocation::Worker worker;
            worker.observe();
        }
        if (allocation::counting)
            ++allocation::count;
        if (allocation::remaining.load(std::memory_order_relaxed) >= 0 &&
            allocation::on_owner.load(std::memory_order_relaxed) == allocation::owner &&
            allocation::remaining.fetch_sub(1, std::memory_order_relaxed) == 0)
            throw std::bad_alloc();
    }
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

void interrupt_append(const aioi::SprCandidates &origin, aioi::detail::SprNeighborhoodStream &stream,
                      aioi::SprMove first, std::size_t width) {
    using namespace aioi;
    // Locate the first clade allocation with individual advances, after
    // the same cursor copy and endpoint reservation as the refill.
    allocation::count = 0;
    allocation::counting = true;
    SprCandidates probe(origin);
    std::vector<SprMove> prefix;
    prefix.reserve(width);
    const auto setup = allocation::count;
    while (prefix.size() < width && probe.next_deferred() && allocation::count == setup)
        prefix.push_back(probe.move());
    allocation::counting = false;
    check(prefix.size() > 1 && prefix.size() < 257, "Expected a clade insertion during the second run");
    TimingSession timing(true);
    allocation::on_owner = true;
    allocation::remaining = static_cast<long>(setup);
    bool failed = false;
    try {
        static_cast<void>(stream.next(first, width));
    } catch (const std::bad_alloc &) {
        failed = true;
    }
    allocation::remaining = -1;
    check(failed && timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)] == prefix.size(),
          "Failed SPR append lost its completed prefix");
}

void offset_refills(const aioi::Tree &genes, const aioi::UndatedDtl &dtl) {
    using namespace aioi;
    constexpr std::size_t offset = 73, width = 8192;
    for (unsigned radius : {0u, 4u}) {
        SprCandidates eager(genes, radius), origin(genes, radius);
        for (std::size_t i = 0; i < offset; ++i)
            check(eager.next() && (i ? origin.next_deferred() : origin.next()), "Short SPR prefix");
        // Copy the same position before and after materializing its tree.
        detail::SprNeighborhoodStream deferred(genes, dtl, origin, 1);
        const auto view = origin.view();
        detail::SprNeighborhoodStream applied(genes, dtl, origin, 1);
        const auto held = canonical_newick(eager.tree());
        std::vector<SprMove> moves;
        while (eager.next())
            moves.push_back(eager.move());
        check(moves.size() / width == (radius ? 0u : 2u) && moves.size() % width >= 1024 &&
                  moves.front().pruned == origin.move().pruned && moves.front().pruned != moves.back().pruned,
              "Expected a mid-cut start, cut crossings and a partial final block");
        if (!radius)
            interrupt_append(origin, applied, moves.front(), width);
        const auto direct = detail::SprDtlNeighborhood::make(genes, dtl, 1);
        check(bool(direct), "Missing eager SPR score control");
        for (std::size_t base = 0; base < moves.size(); base += width) {
            const auto block = std::span<const SprMove>(moves).subspan(base, std::min(width, moves.size() - base));
            const auto control = direct->score(block);
            check(control.values.size() == block.size(), "Incomplete eager SPR score control");
            for (auto *stream : {&deferred, &applied}) {
                TimingSession timing(true);
                const auto &charged = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)];
                if (base == width || radius) {
                    detail::CpuBudget budget(3., tick);
                    check(!stream->next(block.front(), width) && detail::CpuBudget::expired() && charged == 257,
                          "Cancelled refill advanced past the budget poll");
                }
                const auto before = charged;
                // One allowance ends at the last move, the other runs into exhaustion.
                const auto allowance = stream == &deferred ? width : block.size();
                for (std::size_t j = 0; j < block.size(); ++j) {
                    const auto score = stream->next(block[j], allowance - j);
                    check(charged - before == block.size(), "Incorrect SPR refill move count");
                    check(score && score->log_likelihood == control.values[j] &&
                              score->log_unconditional == control.values[j] - control.ascertainment &&
                              score->log_ascertainment_correction == control.ascertainment,
                          "Refill differs from eager SPR scores");
                }
                const auto calls = timing.phases()[static_cast<std::size_t>(TimingPhase::spr_generation)].calls;
                if (!radius)
                    check(calls && calls < block.size(), "Expected aggregated SPR generation timing");
            }
        }
        check(canonical_newick(view.tree()) == held, "Private refill invalidated the caller's SPR view");
    }
}

struct WaitClock {
    struct Failure {};
    static inline unsigned polls;
    static inline bool fail;
    static double read() {
        if (--polls)
            return 0.;
        {
            std::lock_guard lock(allocation::Worker::mutex);
            allocation::Worker::hold = false;
        }
        allocation::Worker::ready.notify_all();
        if (fail)
            throw Failure{};
        return 1.;
    }
};

// Rounding alone misses flush modes and exception masks. Ignore sticky flags.
bool reusable_controls() {
#if defined(__aarch64__) && (defined(__GNUC__) || defined(__clang__))
    std::uint64_t fpcr;
    __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr));
    return fpcr == 0;
#elif defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
    unsigned mxcsr;
    unsigned short x87;
    __asm__ volatile("stmxcsr %0" : "=m"(mxcsr));
    __asm__ volatile("fnstcw %0" : "=m"(x87));
    return (mxcsr & 0xffc0u) == 0x1f80u && x87 == 0x037fu;
#else
    return false;
#endif
}
void refill_workers(const aioi::Tree &genes, const aioi::UndatedDtl &model) {
    using namespace aioi;
    using allocation::Worker;
    constexpr std::size_t full = 8192, long_run = 8 * full;
    const auto direct = detail::SprDtlNeighborhood::make(genes, model, 8);
    check(bool(direct), "Missing refill worker control");
    SprCandidates cursor(genes);
    detail::SprNeighborhoodStream serial(genes, model, cursor, 1);
    std::optional<detail::SprNeighborhoodStream> stream(std::in_place, genes, model, cursor, 8);
    const auto drained = [] {
        std::unique_lock lock(Worker::mutex);
        return Worker::ready.wait_for(lock, std::chrono::seconds(5), [] {
            return Worker::started == Worker::exited;
        });
    };
    // Shrink to one lane, widen, then grow a new team from two lanes
    // after an intervening memory-planned refill.
    const std::size_t widths[] = {full, 2048, 1024, 3073, full, full, 1025, full, full};
    for (std::size_t b = 0; b < std::size(widths); ++b) {
        const auto width = widths[b], allowance = width == full ? long_run : width;
        std::vector<SprMove> moves(width);
        for (auto &move : moves) {
            check(cursor.next_deferred(), "Short worker control cursor");
            move = cursor.move();
        }
        const auto control = direct->score(moves);
        check(control.values.size() == width, "Incomplete worker control block");
        const unsigned helpers = control.workers - 1;
        check(width == full ? helpers == 7 : helpers == (width - 1) / 1024,
              "Expected varying effective refill widths");

        // Record the last poll of the same serial traversal. Hold helpers
        // before they claim a group so the owner performs exactly this work.
        unsigned final_poll = 0;
        {
            detail::CpuBudget budget(1.e9, tick);
            for (std::size_t j = 0; j < width; ++j) {
                const auto score = serial.next(moves[j], allowance - j);
                if (!j)
                    final_poll = static_cast<unsigned>(budget.elapsed()) - 1;
                check(score && score->log_likelihood == control.values[j], "Incorrect serial worker control");
            }
        }
        std::optional<MemoryBudget> budget;
        if (b == 5) {
            MemoryPlan plan;
            plan.limit = std::numeric_limits<std::size_t>::max();
            budget.emplace(plan);
        }
        // The down table is allocated by every active lane before taking
        // work, even when other lanes have already claimed all groups.
        allocation::only_bytes = genes.nodes.size() * sizeof(void *);
        allocation::watch = true;
        const auto attempt = [&](auto &&run) {
            const bool reuse = !budget && reusable_controls();
            const unsigned before = Worker::started;
            const unsigned retained = before - Worker::exited;
            TimingSession timing(true);
            ++Worker::refill;
            Worker::observed = 0;
            run();
            check(Worker::observed == helpers, "Wrong active worker count");
            check(timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)] == width,
                  "Failed or complete worker refill charged incorrect endpoints");
            if (reuse) {
                const auto peak = std::max(retained, helpers);
                check(Worker::started == before + peak - retained && Worker::started - Worker::exited == peak,
                      "Repeated refills launched fresh threads or lost live workers");
            } else {
                check(Worker::started == before + helpers && drained(), "Fallback did not use fresh refill workers");
            }
        };
        if (b == 1 && reusable_controls()) {
            for (bool fail : {false, true}) {
                WaitClock::polls = final_poll + 1; // Include the clock origin.
                WaitClock::fail = fail;
                Worker::hold = true;
                attempt([&] {
                    detail::CpuBudget timer(1., WaitClock::read);
                    bool threw = false;
                    try {
                        check(!stream->next(moves.front(), allowance) && detail::CpuBudget::expired(),
                              "Owner wait missed cancellation");
                    } catch (const WaitClock::Failure &) {
                        threw = true;
                    }
                    check(threw == fail && !WaitClock::polls && !Worker::timed_out,
                          "Owner did not poll while waiting for workers");
                });
            }
        }
        const auto fault = [&](bool owner) {
            attempt([&] {
                allocation::on_owner = owner;
                allocation::remaining = 0;
                bool failed = false;
                try {
                    static_cast<void>(stream->next(moves.front(), allowance));
                } catch (const std::bad_alloc &) {
                    failed = true;
                }
                allocation::remaining = -1;
                check(failed, "Missed active lane allocation failure");
            });
        };
        if (b == 4) {
            fault(true);
            fault(false);
        }
#if defined(FE_DOWNWARD)
        if (b == 8 && reusable_controls()) {
            // Fresh threads can have different rounding from the owner.
            // Require the original launch path and retry under normal controls.
            std::fenv_t original;
            if (std::fegetenv(&original) == 0 && std::fesetround(FE_DOWNWARD) == 0) {
                fault(false);
                check(std::fesetenv(&original) == 0, "Cannot restore rounding environment");
            }
        }
#endif
        attempt([&] {
            const auto exact = [](double x, double y) {
                return std::bit_cast<std::uint64_t>(x) == std::bit_cast<std::uint64_t>(y);
            };
            for (std::size_t j = 0; j < width; ++j) {
                const auto value = stream->next(moves[j], allowance - j);
                check(value && exact(value->log_likelihood, control.values[j]) &&
                          exact(value->log_unconditional, control.values[j] - control.ascertainment) &&
                          exact(value->log_ascertainment_correction, control.ascertainment),
                      "Reused refill changed ordered score bits");
            }
        });
        allocation::watch = false;
        allocation::only_bytes = 0;
        check(stream->workers_used() == 8, "Variable-width refills lost the worker peak");
    }
    check(cursor.next_deferred() && !stream->next(cursor.move(), 1023) && drained(),
          "Disabled stream retained workers");
    allocation::only_bytes = genes.nodes.size() * sizeof(void *);
    allocation::watch = true;
    struct Case {
        unsigned radius;
        std::size_t allowance;
        bool switch_plan = false;
    };
    for (const auto [radius, allowance, switch_plan] :
         {Case{0, full}, Case{32, long_run}, Case{0, long_run, true}, Case{0, long_run}}) {
        SprCandidates source(genes, radius);
        stream.emplace(genes, model, source, 8);
        ++Worker::refill;
        const unsigned before = Worker::started;
        check(source.next_deferred() && stream->next(source.move(), allowance) && Worker::started == before + 7,
              "Missing independent stream workers");
        if (radius || allowance == full || !reusable_controls())
            check(drained(), "Ineligible stream kept workers");
        else
            check(Worker::started - Worker::exited == 7, "Independent stream lost live workers");
        if (switch_plan) {
            MemoryPlan plan;
            plan.limit = std::numeric_limits<std::size_t>::max();
            MemoryBudget budget(plan);
            check(source.next_deferred() && stream->next(source.move(), allowance - 1) && drained(),
                  "Memory plan during cached readout retained workers");
        }
        stream.reset();
        check(drained(), "Stream teardown left workers alive");
    }
    allocation::watch = false;
    allocation::only_bytes = 0;
}

void large_refills() {
    using namespace aioi;
    constexpr unsigned tips = 4096;
    const auto genes = parse_newick(tree_text(0, tips) + ";", false);
    const auto species = parse_newick(tree_text(0, 8) + ";", true);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = .9;
    for (unsigned i = 0; i < tips; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string(i % 8);
    const UndatedDtl model(species, quality, mapping, {.19, .11, .23});
    allocation::owner = true;
    refill_workers(genes, model);

    // A cursor copy owns two complete node arrays. Isolate those allocations
    // from the smaller per-row and per-endpoint allocations of the scorer.
    const auto compare = [&](const Tree &tree, detail::SprNeighborhoodStream &stream,
                             const detail::SprDtlNeighborhood::Block &control,
                             std::span<const SprMove> moves, std::size_t allowance, bool copied, bool timed = true) {
        check(control.values.size() == moves.size(), "Incomplete large SPR control");
        TimingSession timing(timed);
        const auto &charged = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)];
        allocation::only_bytes = tree.nodes.size() * sizeof(Node);
        allocation::count = 0;
        allocation::counting = true;
        for (std::size_t i = 0; i < moves.size(); ++i) {
            const auto score = stream.next(moves[i], allowance - i);
            check(score && score->log_likelihood == control.values[i] &&
                      score->log_unconditional == control.values[i] - control.ascertainment &&
                      score->log_ascertainment_correction == control.ascertainment,
                  "Large SPR refill changed an ordered score");
            check(charged == (timed ? moves.size() : 0), "Large SPR refill charged the wrong endpoints");
        }
        allocation::counting = false;
        allocation::only_bytes = 0;
        check(copied ? allocation::count >= 2 : allocation::count == 0,
              copied ? "Missing SPR cursor copy control" : "Warm SPR refill still copies complete trees");
    };
    const auto collect = [](SprCandidates &eager, std::size_t n) {
        std::vector<SprMove> moves(n);
        for (auto &move : moves) {
            check(eager.next(), "Short large SPR reference");
            move = eager.move();
        }
        return moves;
    };

    // Begin mid-cut with a materialized predecessor and a deferred prefix.
    // Force clade hash collisions in the private cursor only.
    constexpr std::size_t offset = 7077;
    SprCandidates eager(genes), origin(genes, 0, 0);
    for (std::size_t i = 0; i < offset; ++i)
        check(eager.next() && (i ? origin.next_deferred() : origin.next()), "Short large SPR prefix");
    detail::SprNeighborhoodStream stream(genes, model, origin, 3);
    const auto view = origin.view();
    const auto direct = detail::SprDtlNeighborhood::make(genes, model, 3);
    check(bool(direct), "Missing large SPR control");
    const auto cancel = [](detail::SprNeighborhoodStream &scores, SprMove first, std::size_t allowance,
                           double polls, std::size_t expected) {
        TimingSession timing(true);
        detail::CpuBudget budget(polls, tick);
        check(!scores.next(first, allowance), "Cancelled warm SPR refill published a score");
        check(detail::CpuBudget::expired(), "Warm SPR refill did not reach cancellation");
        check(timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)] == expected,
              "Cancelled warm SPR refill charged the wrong prefix");
    };
    const std::size_t widths[] = {1024, 8192, 3073, 2049, 8192, 8192, 1571, 8192, 4096, 1025, 8181, 8192};
    for (std::size_t b = 0; b < std::size(widths); ++b) {
        const auto moves = collect(eager, widths[b]);
        const auto control = direct->score(moves);
        const auto allowance = widths[b] == 8192 ? std::size_t{65536} : widths[b];
        if (b == 2) {
            // The next cut introduces new adjacent clades before poll 257.
            // Locate two allocations independently with scalar advances.
            SprCandidates probe(origin);
            const auto warm = widths[0] + widths[1];
            check(probe.skip_deferred(warm) == warm, "Missing warm cursor prefix");
            allocation::count = 0;
            allocation::counting = true;
            std::size_t prefix = 0;
            while (prefix < 257 && probe.next_deferred() && !allocation::count)
                ++prefix;
            const auto inserted = allocation::count;
            auto second = prefix + 1;
            while (second < 257 && probe.next_deferred() && allocation::count == inserted)
                ++second;
            allocation::counting = false;
            check(prefix > 1 && second < 257 && moves.front().pruned != moves[prefix].pruned,
                  "Missing warm clade insertions");
            const auto fault = [&](bool owner, long after, std::size_t expected) {
                TimingSession timing(true);
                allocation::on_owner = owner;
                allocation::remaining = after;
                bool failed = false;
                try {
                    static_cast<void>(stream.next(moves.front(), allowance));
                } catch (const std::bad_alloc &) {
                    failed = true;
                }
                allocation::remaining = -1;
                check(failed && timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)] == expected,
                      "Warm allocation failure changed SPR position or accounting");
            };
            fault(true, 0, 0);  // Endpoint buffer.
            fault(true, 1, prefix);
            fault(true, 1 + static_cast<long>(inserted), second);
            fault(false, 0, moves.size());  // Worker after all insertions.
            cancel(stream, moves.front(), allowance, 1., 0);
            cancel(stream, moves.front(), allowance, 2., 1);
            cancel(stream, moves.front(), allowance, 3., 257);
            // Entry plus 13 generation polls. The first scoring poll is
            // deterministic even when workers claim all remaining groups.
            cancel(stream, moves.front(), allowance, 15., moves.size());
        }
        if (b == 4 || b == 6) {
            MemoryPlan plan;
            plan.limit = std::numeric_limits<std::size_t>::max();
            MemoryBudget budget(plan);
            compare(genes, stream, control, moves, allowance, true);
        } else {
            compare(genes, stream, control, moves, allowance, !b, b != 8);
        }
    }
    check(stream.workers_used() == 3 && &view.tree() == &origin.tree(), "Private trial affected its owner");
    check(eager.next() && !stream.next(eager.move(), 1023) && !stream.next(eager.move(), 8192),
          "Short allowance did not disable a warm SPR stream");

    // Reach exhaustion partway through a bulk run. Cancel inside serial
    // scoring after the short read, then retry the complete final block.
    SprCandidates tail(genes);
    constexpr std::size_t last = 1291;
    const auto start = tail.unrestricted_size().value() - 8192 - last;
    check(tail.skip_deferred(start) == start, "Missing late SPR cursor");
    detail::SprNeighborhoodStream ending(genes, model, tail, 1);
    auto moves = collect(tail, 8192);
    compare(genes, ending, direct->score(moves), moves, 16384, true);
    moves = collect(tail, last);
    check(!tail.next(), "Late SPR cursor did not end at expected placement");
    cancel(ending, moves.front(), 8192, 18., last);
    compare(genes, ending, direct->score(moves), moves, 8192, false);
    {
        TimingSession timing(true);
        check(!ending.next(moves.back(), 8192) && !ending.next(moves.back(), 8192) &&
                  !timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)],
              "Exhausted private SPR cursor restarted");
    }

    // Exercise the old copying path with the same large layout under a
    // radius, with duplicate labels, and with a smaller unrestricted tree.
    const auto excluded = [&](const Tree &tree, unsigned radius) {
        SprCandidates cursor(tree, radius);
        detail::SprNeighborhoodStream fallback(tree, model, cursor, 1);
        const auto reference = detail::SprDtlNeighborhood::make(tree, model, 1);
        check(bool(reference), "Missing excluded SPR control");
        for (unsigned i = 0; i < 3; ++i) {
            const auto moves = collect(cursor, 8192);
            compare(tree, fallback, reference->score(moves), moves, 65536, true);
        }
    };
    excluded(genes, 32);
    auto duplicate = genes;
    for (auto &node : duplicate.nodes)
        if (node.label == "g4095")
            node.label = "g0";
    excluded(duplicate, 0);
    excluded(parse_newick(tree_text(0, 256) + ";", false), 0);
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
    offset_refills(genes, dtl);

    // Both an undersized suffix and an unsupported degree-three root
    // return to scalar scoring after charging just the first probe.
    for (const auto &text : {tree_text(0, 16), "(" + tree_text(0, 16) + "," + tree_text(16, 32) + ",g32)"}) {
        const auto tree = parse_newick(text + ";", false);
        SprCandidates eager(tree);
        detail::SprNeighborhoodStream stream(tree, dtl, eager, 1);
        check(eager.next(), "Missing fallback prefix");
        const auto first = eager.move();
        std::size_t probe_count = 1;
        while (probe_count < 1024 && eager.next())
            ++probe_count;
        check((probe_count == 1024) == tree.unrooted, "Unexpected fallback cursor size");
        TimingSession timing(true);
        check(!stream.next(first, 1024) && !stream.next(first, 1024) && !stream.workers_used() &&
                  timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)] == probe_count,
              "Disabled refill charged the wrong prefix");
    }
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

void routed_blocks() {
    using namespace aioi;
    constexpr unsigned tips = 4096;
    const auto genes = parse_newick(tree_text(0, tips) + ";", false);
    const auto species = parse_newick(tree_text(0, 8) + ";", true);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = .9;
    for (unsigned i = 0; i < tips; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string(i % 8);
    mapping["g16"] = "g3";
    mapping["g2049"] = mapping.at("g2048");
    const UndatedDtl model(species, quality, mapping, {.19, .11, .23});
    const auto indexed = detail::SprDtlNeighborhood::make(genes, model, 4);
    const auto ordinary = detail::SprDtlNeighborhood::make(genes, model, 4);
    check(indexed && ordinary, "Missing routing controls");
    // Install the plan only after both workspaces have prepared twins.
    MemoryPlan plan;
    plan.limit = std::numeric_limits<std::size_t>::max();
    const auto order = postorder(genes);
    // First cuts in consecutive 16-tip subtrees occupy the same slot.
    const auto a = order[0], b = order[detail::CutEquivalence::limit], c = order[1];
    const auto x = order[tips - 1], twin = order[tips], y = order[tips + 2];
    check(genes.nodes[b].label == "g16" && genes.nodes[x].label == "g2048" &&
              genes.nodes[twin].label == "g2049", "Unexpected routing fixture order");
    std::vector<SprMove> full;
    for (const auto cut : {a, c}) {
        for (std::size_t i = tips - 1; i + 1 < order.size(); ++i)
            full.push_back({cut, order[i]});
        full.push_back(full.back());
    }
    TimingSession timing(true);
    const auto &hits = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_sister_reuses)];
    const auto compare = [&](const std::vector<SprMove> &moves, std::size_t reuses, unsigned workers) {
        const auto before = hits;
        const auto result = indexed->score(moves);
        check(hits - before == reuses, "Incorrect indexed routing work");
        MemoryBudget budget(plan);
        const auto control = ordinary->score(moves);
        check(hits - before == 2 * reuses && result.workers == workers && control.workers == workers,
              "Routed block changed unique work or worker width");
        const auto exact = [](double u, double v) {
            return std::bit_cast<std::uint64_t>(u) == std::bit_cast<std::uint64_t>(v);
        };
        check(result.values.size() == moves.size() && control.values.size() == moves.size() &&
                  exact(result.ascertainment, control.ascertainment) &&
                  std::equal(result.values.begin(), result.values.end(), control.values.begin(), exact),
              "Routed block changed ordered score bits");
        return result;
    };

    // Stop on the first traversal poll, after routing but before any
    // lane-local allocations. Each cut has a twin and a repeated endpoint.
    const auto cancel = [&](auto &table) {
        detail::CpuBudget stop(2., tick);
        allocation::count = 0;
        allocation::counting = true;
        const auto result = table->score(full);
        allocation::counting = false;
        check(result.values.empty() && detail::CpuBudget::expired() && !hits,
              "Cancelled routing published a block");
        return allocation::count;
    };
    const auto compact = cancel(indexed);
    {
        MemoryBudget budget(plan);
        check(cancel(ordinary) >= compact + full.size() - 4, "Still allocating one node per distinct route");
    }
    // x had index zero before cancellation. Reassign zero to y, then
    // force A/B/A replacement, including the equivalent target of A.
    const auto aba = compare({{a, y}, {a, x}, {a, twin}, {b, x}, {a, twin}, {a, x}}, 2, 3);
    check(aba.values[0] != aba.values[1] && aba.values[1] != aba.values[3],
          "Routing fixture failed to distinguish targets or colliding cuts");
    // Saved A hits must not displace the pending B. B wins publication.
    compare({{b, x}, {a, twin}, {b, twin}, {a, x}}, 3, 1);
    compare({{b, x}, {b, twin}, {a, y}}, 3, 0);

    // The index needs no optional allocation. Fail required lane storage
    // after routing, then retry the same full block with no new saved hits.
    const auto before = hits;
    allocation::owner = true;
    allocation::on_owner = true;
    allocation::only_bytes = genes.nodes.size() * sizeof(void *);
    allocation::remaining = 0;
    bool failed = false;
    try {
        static_cast<void>(indexed->score(full));
    } catch (const std::bad_alloc &) {
        failed = true;
    }
    allocation::remaining = -1;
    allocation::only_bytes = 0;
    check(failed && hits == before, "Required routing retry failure was swallowed or published");
    compare(full, 5, 4);
    compare(full, full.size(), 0);
    std::vector<SprMove> narrow(full.begin(), full.begin() + 1026);
    for (auto &move : narrow)
        move.pruned = b;
    compare(narrow, 1, 2);
    compare(full, full.size() - 1025, 2);
    full.push_back({b, x});
    compare(full, full.size() - 1, 1);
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
        TimingSession timing(true);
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
        check(!timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_source_hits)],
              "Small state space used source rows");
        check(cached_allocations < plain_allocations, "Outside replay failed to avoid solver allocations");
        // Allow cursor generation to finish and cancel inside a warm refill.
        check(cursor.next(), "Missing cancellation block");
        detail::CpuBudget budget(256., tick);
        check(!cached.next(cursor.move(), width) && detail::CpuBudget::expired(),
              "Interrupted replay published a partial block");
    }

    // With no duplication or loss, this same-species pair produces zero
    // rows unless the move separates it. Replay must keep their -inf scale
    // and advance past unavailable scores in exactly the ordinary order.
    mapping["g3"] = "g2";
    UndatedDtl zero(species, quality, mapping, {0., .05, 0.});
    SprCandidates cursor(genes);
    detail::SprNeighborhoodStream cached(genes, zero, cursor, 1), parallel(genes, zero, cursor, 8);
    std::vector<SprMove> moves(width);
    for (auto &move : moves) {
        check(cursor.next(), "Short zero-row cursor");
        move = cursor.move();
    }
    const auto ordinary = detail::SprDtlNeighborhood::make(genes, zero, 1);
    check(bool(ordinary), "Missing ordinary zero-row workspace");
    const auto block = ordinary->score(moves);
    check(block.values.size() == width, "Incomplete zero-row control");
    std::size_t unavailable = 0;
    for (std::size_t j = 0; j < width; ++j) {
        const auto a = cached.next(moves[j], count - j), b = parallel.next(moves[j], count - j);
        if (block.values[j] == -std::numeric_limits<double>::infinity()) {
            check(!a && !b, "Zero outside row produced a finite score");
            ++unavailable;
        } else {
            check(a && b, "Finite placement lost in a block with zero outside rows");
            check(a->log_likelihood == block.values[j] && b->log_likelihood == block.values[j],
                  "Replay changed a finite score in a block with zero outside rows");
        }
    }
    check(unavailable && unavailable < width && parallel.workers_used() == 8, "Missing mixed zero-row coverage");
}

void replay_rows_and_retries() {
    using namespace aioi;
    // Repeated subtrees with distinct sisters give both full and delta
    // replays, including fresh child solves below replayed parents.
    constexpr unsigned taxa = 128, tips = 4 * taxa;
    const auto species = parse_newick(tree_text(0, taxa) + ";", true);
    const auto genes = parse_newick(tree_text(0, tips) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = 1.;
    for (unsigned i = 0; i < tips; ++i)
        mapping["g" + std::to_string(i)] = "g" + std::to_string(i % taxa);
    UndatedDtl model(species, quality, mapping, {.38, .00018, .016});
    const auto single = detail::SprDtlNeighborhood::make(genes, model, 1);
    const auto multi = detail::SprDtlNeighborhood::make(genes, model, 8);
    check(single && multi, "Missing ordinary replay controls");
    SprCandidates cursor(genes);
    detail::SprNeighborhoodStream cached(genes, model, cursor, 1), parallel(genes, model, cursor, 8);
    constexpr std::size_t width = 8192, count = 4 * width;
    std::vector<SprMove> moves(width);
    allocation::owner = true;
    allocation::only_bytes = species.nodes.size() * sizeof(double);
    for (std::size_t start = 0; start < count; start += width) {
        for (auto &move : moves) {
            check(cursor.next(), "Short delta replay cursor");
            move = cursor.move();
        }
        // Direct workspaces never prepare the outside table.
        const auto ordinary = single->score(moves);
        const auto threaded = multi->score(moves);
        check(ordinary.values.size() == width && threaded.workers == 8 && ordinary.values == threaded.values,
              "Uncached positive-transfer block changed with worker count");
        if (start == count - width) {
            // Fail partway through an already warm traversal. Each stream
            // must propagate the error and retry the very same block.
            for (auto *stream : {&cached, &parallel}) {
                allocation::on_owner = stream == &cached;
                allocation::remaining = 32;
                bool failed = false;
                try {
                    static_cast<void>(stream->next(moves.front(), width));
                } catch (const std::bad_alloc &) {
                    failed = true;
                }
                allocation::remaining = -1;
                check(failed, "Row allocation fault missed the warm traversal");
            }
        }
        allocation::count = 0;
        for (std::size_t j = 0; j < width; ++j) {
            const auto remaining = count - start - j;
            allocation::counting = start == width && j == 0;
            const auto a = cached.next(moves[j], remaining);
            allocation::counting = false;
            const auto b = parallel.next(moves[j], remaining);
            check(a && b, "Missing score during replay or retry");
            for (const auto *score : {&*a, &*b})
                check(score->log_likelihood == ordinary.values[j] &&
                          score->log_unconditional == ordinary.values[j] - ordinary.ascertainment &&
                          score->log_ascertainment_correction == ordinary.ascertainment,
                      "Replayed outside values or path scale differed from an uncached solve");
        }
        // Count only a warmed, uninterrupted refill. Fresh solves still
        // allocate, but borrowing and scratch avoid a row per placement.
        if (start == width)
            check(allocation::count > 0 && allocation::count < width,
                  "Replay still allocated a state vector per placement");
    }
    allocation::only_bytes = 0;
    check(cached.workers_used() == 1 && parallel.workers_used() == 8, "Incorrect delta replay worker count");
}

void ordered_dot() {
#if AIOI_NATIVE_AVX20_ENABLED
    using namespace aioi::detail::dense_avx;
    if (!available_512())
        return;
    const auto verify = [](const double *g, const double *x, std::size_t n) {
        // Force an independently rounded product even on a native FMA build.
        const auto term = [&](std::size_t i) {
            volatile double product = g[i] * x[i];
            return product;
        };
        double expected = 0.;
        const auto end = n - n % 8;
        for (std::size_t j = 0; j < 8; ++j) {
            double partial = 0.;
            for (auto i = j; i < end; i += 8)
                partial += term(i);
            expected += partial;
        }
        for (auto i = end; i < n; ++i)
            expected += term(i);
        check(std::bit_cast<std::uint64_t>(dot_512(g, x, n)) == std::bit_cast<std::uint64_t>(expected),
              "Changed eight-lane graft dot order");
    };
    for (std::size_t n : {0u, 1u, 7u, 8u, 9u, 15u, 16u, 17u, 511u, 1023u, 1999u, 4095u}) {
        std::vector<double> left(n + 1), right(n + 3);
        auto *x = left.data() + 1;
        auto *g = right.data() + 3;
        for (std::size_t i = 0; i < n; ++i) {
            x[i] = 1. / static_cast<double>(1 + (13 * i) % 17);
            g[i] = static_cast<double>(i % 23) / 29.;
        }
        verify(g, x, n);
    }
    // Offset both inputs by one double. The large terms straddle a block
    // boundary so lane 0 absorbs six additions of 2 before lane 7 cancels it.
    alignas(64) std::array<double, 24> g, x;
    g.fill(1.);
    x.fill(1.);
    g[8] = -0x1p54;
    g[9] = 0x1p54;
    for (std::size_t tail = 0; tail < 8; ++tail)
        verify(g.data() + 1, x.data() + 1, 16 + tail);
#endif
}

void weighted_targets() {
    using namespace aioi;
    constexpr unsigned taxa = 256, tips = 4096;
    constexpr std::size_t width = 8192, allowance = 128 * (2 * tips - 1);
    const auto species = parse_newick(tree_text(0, taxa) + ";", true);
    const auto genes = parse_newick(tree_text(0, tips) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = 1.;
    for (unsigned i = 0; i < tips; ++i) {
        const auto index = (2 * (i / 16) + i % 2 + (i % 16 == 1 ? 2 : 0)) % taxa;
        mapping["g" + std::to_string(i)] = "g" + std::to_string(index);
    }
    UndatedDtl dtl(species, quality, mapping, {.38, .00018, .016});
    SprCandidates cursor(genes);
    const auto control = detail::SprDtlNeighborhood::make(genes, dtl, 8);
    check(bool(control), "Missing ordinary target scorer");
    detail::SprNeighborhoodStream weighted(genes, dtl, cursor, 8), denied(genes, dtl, cursor, 8);
    TimingSession timing(true);
    const auto &used = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_weighted_targets)];
    const auto &saved_rows = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_outside_rows)];
    const auto &rejoins = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_outside_rejoins)];
    const auto &paths = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_path_reuses)];
    allocation::owner = true;
    std::vector<SprMove> moves(width);
    for (unsigned pass = 0; pass < 2; ++pass) {
        for (auto &move : moves) {
            check(cursor.next_deferred(), "Short weighted cursor");
            move = cursor.move();
        }
        const auto ordinary = control->score(moves);
        check(ordinary.values.size() == width, "Missing target scores");
        const auto compare = [&](detail::SprNeighborhoodStream &stream, bool exact) {
            for (std::size_t j = 0; j < width; ++j) {
                const auto score = stream.next(moves[j], allowance - pass * width - j);
                check(score && close(score->log_likelihood, ordinary.values[j]) &&
                          score->log_ascertainment_correction == ordinary.ascertainment &&
                          close(score->log_unconditional, ordinary.values[j] - ordinary.ascertainment),
                      "Weighted graft changed likelihood or scale");
                if (exact)
                    check(score->log_likelihood == ordinary.values[j], "Ordinary graft fallback changed");
            }
        };
        if (!pass) {
            compare(weighted, false);
            check((used > 0) == reusable_controls(), "Wrong weighted target dispatch");
            check((rejoins > 0) == reusable_controls(), "Wrong bounded outside replay dispatch");
            check(saved_rows == genes.nodes.size(), "Incomplete weighted outside reference");
            const auto before = used;
            const auto replayed = rejoins;
            allocation::only_bytes = genes.nodes.size() * species.nodes.size() * sizeof(double);
            allocation::on_owner = true;
            allocation::remaining = 0;
            compare(denied, true);
            check(saved_rows == 2 * genes.nodes.size(), "Weight allocation fault lost outside rows");
            if (before)
                check(allocation::remaining < 0, "Target weight allocation fault not reached");
            allocation::remaining = -1;
            allocation::only_bytes = 0;
            check(used == before, "Failed table published weights");
            check(rejoins == replayed, "Failed table enabled bounded outside replay");
        } else {
            const auto before = used;
            const auto replayed = rejoins;
            MemoryPlan plan;
            plan.limit = std::numeric_limits<std::size_t>::max();
            MemoryBudget budget(plan);
            compare(weighted, true);
            check(used == before, "Installed memory plan retained target weights");
            check(rejoins == replayed, "Installed memory plan retained bounded outside replay");
        }
    }

    check(!paths, "Unexpected path sharing on a cold or memory-planned refill");
    // Consume an ordinary cold refill, a complete wide one and a short
    // final refill. A scalar suffix must remain available to the caller.
    constexpr std::size_t blocks = 10, tail = 682;
    SprCandidates late(genes);
    const auto start = late.unrestricted_size().value() - blocks * width - tail;
    check(late.skip_deferred(start) == start, "Missing late wide SPR cursor");
    detail::SprNeighborhoodStream wide(genes, dtl, late, 8);
    const auto &charged = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)];
    for (std::size_t b = 0; b < blocks; ++b) {
        for (auto &move : moves) {
            check(late.next_deferred(), "Short wide cursor");
            move = late.move();
        }
        const auto ordinary = control->score(moves);
        check(ordinary.values.size() == width, "Missing ordinary refill scores");
        if (b == 1) {
            // Cancel beyond the first 8,192 candidates. The next read
            // must replay the same endpoints, including clade insertions.
            const auto before = charged;
            detail::CpuBudget budget(40., tick);
            check(!wide.next(moves.front(), allowance) && detail::CpuBudget::expired() &&
                      charged - before > width && charged - before < 8 * width,
                  "Wide SPR refill missed its cancellation point");
        }
        const auto before = charged;
        for (std::size_t j = 0; j < width; ++j) {
            const auto score = wide.next(moves[j], allowance - b * width - j);
            check(score && close(score->log_likelihood, ordinary.values[j]) &&
                      close(score->log_unconditional, ordinary.values[j] - ordinary.ascertainment),
                  "Wide SPR aggregation changed ordered scores");
        }
        const auto expected = b == 0 ? width : b == 1 ? 8 * width : b == blocks - 1 ? width + tail : 0;
        check(charged - before == expected, "Unexpected wide SPR refill size");
        if (b <= 1)
            check((paths > 0) == (b && reusable_controls()), "Wrong warm pruned path dispatch");
    }
    for (std::size_t i = 0; i < tail; ++i)
        check(late.next_deferred() && !wide.next(late.move(), allowance), "Wide SPR swallowed a scalar tail");
    check(!late.next_deferred(), "Unexpected endpoints after wide SPR tail");
}

void repeated_cut_dots() {
    using namespace aioi;
    constexpr unsigned taxa = 64, tips = 512;
    constexpr std::size_t width = 8192;
    // Eight lanes of eight tags and vectors, plus a hit count per lane.
    // Distinguish this allocation from ordinary state-sized solves.
    constexpr auto source_bytes =
        8 * (8 * (sizeof(std::size_t) + sizeof(std::vector<double>)) + sizeof(std::size_t));
    allocation::owner = true;
    const auto species = parse_newick(tree_text(0, taxa) + ";", true);
    const auto genes = parse_newick(tree_text(0, tips) + ";", false);
    QualityResult quality;
    std::map<std::string, std::string> mapping;
    for (const auto &label : species.leaf_labels())
        quality.species[label].detection = 1.;
    // Repeat both tips and ordered subtrees without any same-species
    // sisters. In particular, g0 and g8 have different opposite rows.
    for (unsigned i = 0; i < tips; ++i) {
        const auto index = (2 * (i / 16) + i % 2 + (i % 16 == 1 ? 2 : 0)) % taxa;
        mapping["g" + std::to_string(i)] = "g" + std::to_string(index);
    }
    UndatedDtl model(species, quality, mapping, {.38, .00018, .016});
    std::vector<NodeId> leaves;
    for (const auto id : postorder(genes))
        if (genes.nodes[id].leaf())
            leaves.push_back(id);
    std::vector<SprMove> moves(width);
    const auto refill = [&](SprCandidates &cursor) {
        for (auto &move : moves) {
            check(cursor.next(), "Short repeated-cut cursor");
            move = cursor.move();
        }
    };
    const auto compare = [&](detail::SprNeighborhoodStream &stream, std::size_t remaining,
                             const detail::SprDtlNeighborhood::Block &ordinary) {
        const auto exact = [](double a, double b) {
            return std::bit_cast<std::uint64_t>(a) == std::bit_cast<std::uint64_t>(b);
        };
        check(ordinary.values.size() == width, "Incomplete repeated-cut control");
        for (std::size_t j = 0; j < width; ++j) {
            const auto score = stream.next(moves[j], remaining - j);
            check(score && exact(score->log_likelihood, ordinary.values[j]) &&
                      exact(score->log_unconditional, ordinary.values[j] - ordinary.ascertainment) &&
                      exact(score->log_ascertainment_correction, ordinary.ascertainment),
                  "Repeated cut changed an ordered score or path scale");
        }
    };

    const auto inspect = [&](const Tree &tree, const UndatedDtl &dtl, std::size_t blocks, bool twins = false) {
        SprCandidates cursor(tree);
        detail::SprNeighborhoodStream serial(tree, dtl, cursor, 1), parallel(tree, dtl, cursor, 8);
        const auto direct = detail::SprDtlNeighborhood::make(tree, dtl, 8);
        check(bool(direct), "Missing uncached repeated-cut control");
        TimingSession timing(true);
        const auto &hits = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_dot_hits)];
        const auto &sources = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_source_hits)];
        const auto &charged = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)];
        const auto &sisters = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_sister_reuses)];
        std::optional<double> first, other;
        for (std::size_t b = 0; b < blocks; ++b) {
            const auto remaining = (blocks - b) * width;
            refill(cursor);
            const auto before = hits, source_before = sources;
            const auto ordinary = direct->score(moves);
            check(hits == before && sources == source_before, "Direct neighborhoods used stream caches");
            if (b == 1) {
                // Expire well into a warm traversal. A retry must see
                // exactly the same committed rows as the uninterrupted run.
                {
                    detail::CpuBudget budget(4096., tick);
                    check(!serial.next(moves.front(), remaining) && detail::CpuBudget::expired() &&
                              hits == before && sources == source_before,
                          "Cancelled refill published partial cache work");
                }
                // Hold helpers until the owner cancels inside the traversal,
                // then retry with all lanes and the same dot table.
                ++allocation::Worker::refill;
                allocation::Worker::hold = true;
                allocation::only_bytes = tree.nodes.size() * sizeof(void *);
                allocation::watch = true;
                WaitClock::polls = 512;
                WaitClock::fail = false;
                detail::CpuBudget budget(1., WaitClock::read);
                check(!parallel.next(moves.front(), remaining) && detail::CpuBudget::expired() &&
                          !allocation::Worker::timed_out && hits == before && sources == source_before,
                      "Cancelled parallel refill published partial cache work");
                allocation::watch = false;
                allocation::only_bytes = 0;
            }
            const auto charged_before = charged, sisters_before = sisters;
            compare(serial, remaining, ordinary);
            const auto middle = hits, charged_middle = charged, sisters_middle = sisters;
            const auto source_middle = sources;
            compare(parallel, remaining, ordinary);
            check(middle - before == hits - middle, "Dot reuse depends on scheduling or a cancelled block");
            // Each cut has fewer than 1024 targets, so group boundaries
            // are identical across widths. Some targets require fresh fills.
            check(source_middle - source_before == sources - source_middle &&
                      (sources - source_middle) + (hits - middle) + (sisters - sisters_middle) < width,
                  "Source hits depend on scheduling or leave no fresh fills");
            check(charged_middle - charged_before == width && charged - charged_middle == width &&
                      sisters_middle - sisters_before == sisters - sisters_middle,
                  "Threaded stream changed candidate or sister reuse counts");
            if (!b)
                check(!hits, "A new tree or parameter generation inherited dots");
            for (std::size_t j = 0; j < width; ++j)
                if (moves[j].target == leaves.back()) {
                    if (moves[j].pruned == leaves[0])
                        first = ordinary.values[j];
                    if (moves[j].pruned == leaves[8])
                        other = ordinary.values[j];
                }
        }
        check(first && other && *first != *other, "Equal cut rows did not exercise different path scales");
        check(serial.workers_used() == 1 && parallel.workers_used() == 8, "Missing repeated-cut workers");
        check(hits > 0 && (sisters > 0) == twins, "Expected raw dot hits independent of sister symmetry");
        const auto report = timing.json();
        check(sources > 0 && report.find("\"spr_dtl_source_hits\":" + std::to_string(sources)) != std::string::npos,
              "Expected real source hits in the timing report");
        check(report.find("\"spr_dtl_dot_hits\":" + std::to_string(hits)) != std::string::npos,
              "Missing dot hits in the timing report");
    };
    inspect(genes, model, 12);
    inspect(genes, *model.with_parameters({.38, .008, .016}), 4);
    auto changed = genes;
    apply_spr(changed, {leaves[40], leaves[1]});
    inspect(changed, model, 4);
    // Twin reuse compacts the moves before dot staging and remaps the
    // results afterward. Exercise both caches in the same refill.
    auto twins = mapping;
    twins["g511"] = twins.at("g510");
    inspect(genes, UndatedDtl(species, quality, twins, {.38, .00018, .016}), 4, true);

    // A radius larger than the diameter gives the same moves but is
    // still a restricted cursor. Compare every fallback to the same rows.
    SprCandidates cursor(genes);
    detail::SprNeighborhoodStream active(genes, model, cursor, 1), fault(genes, model, cursor, 1),
        no_sources(genes, model, cursor, 1),
        short_run(genes, model, cursor, 1), planned(genes, model, cursor, 1),
        switched(genes, model, cursor, 1), restricted(genes, model, SprCandidates(genes, 32), 1);
    const auto direct = detail::SprDtlNeighborhood::make(genes, model, 1);
    check(bool(direct), "Missing fallback control");
    TimingSession timing(true);
    const auto &hits = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_dot_hits)];
    const auto &sources = timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dtl_source_hits)];
    for (std::size_t b = 0; b < 2; ++b) {
        refill(cursor);
        const auto ordinary = direct->score(moves);
        const auto remaining = (4 - b) * width;
        // The last node-sized allocation on the first serial refill is
        // a lazy dot row. Calibrate on the identical healthy stream.
        allocation::only_bytes = b ? source_bytes : genes.nodes.size() * sizeof(double);
        const auto count = [&](auto &stream, std::size_t left) {
            allocation::count = 0;
            allocation::counting = true;
            compare(stream, left, ordinary);
            allocation::counting = false;
            return allocation::count;
        };
        const auto start = hits, source_start = sources;
        const auto healthy = count(active, remaining);
        const auto before = hits, source_before = sources;
        check(source_before > source_start, "Missing repeated sources on a healthy refill");
        if (!b) {
            check(healthy > 0, "Missing lazy row allocations");
            allocation::on_owner = true;
            allocation::remaining = static_cast<long>(healthy) - 1;
        } else {
            check(!healthy, "Warm refill allocated the source table again");
            allocation::only_bytes = species.nodes.size() * sizeof(double);
        }
        const auto fallback = count(fault, remaining);
        check(allocation::remaining == -1, "Optional row allocation fault missed");
        check(sources - source_before == (b ? 0 : source_before - source_start),
              "Source rows outlived the failed dot cache");
        const auto source_fallback = sources;
        const auto plain = count(short_run, (2 - b) * width);
        allocation::only_bytes = 0;
        if (b)
            check(hits && fallback < plain, "Dot allocation failure lost outside reuse");
        allocation::only_bytes = source_bytes;
        check(!count(restricted, remaining), "Restricted stream allocated source rows");
        {
            MemoryPlan plan;
            plan.limit = std::numeric_limits<std::size_t>::max();
            MemoryBudget budget(plan);
            check(!count(planned, remaining), "Explicit plan allocated source rows");
            if (b)
                check(!count(switched, remaining), "Installed plan recreated source rows");
        }
        check(hits == before && sources == source_fallback, "Ineligible stream reused dots or sources");
        if (!b) {
            for (unsigned lanes = 2; lanes < 8; ++lanes) {
                detail::SprNeighborhoodStream stream(genes, model, SprCandidates(genes), lanes);
                const auto prior = sources;
                compare(stream, remaining, ordinary);
                check(stream.workers_used() == lanes && sources - prior == source_before - source_start && !hits,
                      "Source reuse changed at intermediate worker width");
            }
            check(count(switched, remaining) == 1, "Missing cold source allocation");
            allocation::remaining = 0;
        }
        const auto dot_prior = hits, source_prior = sources;
        check(count(no_sources, remaining) == (b ? 0 : 1) && allocation::remaining == -1 &&
                  sources == source_prior && hits - dot_prior == before - start,
              "Source allocation failure changed dot reuse or retried allocation");
        allocation::only_bytes = 0;
    }

    // Fail the cursor copy itself after accumulating hits. The next
    // attempt must recompute this same block without the released cache.
    refill(cursor);
    const auto ordinary = direct->score(moves);
    const auto before = hits, source_before = sources;
    allocation::remaining = 0;
    bool failed = false;
    try {
        static_cast<void>(active.next(moves.front(), 2 * width));
    } catch (const std::bad_alloc &) {
        failed = true;
    }
    allocation::remaining = -1;
    check(failed, "Warm cursor allocation fault missed");
    compare(active, 2 * width, ordinary);
    check(hits == before && sources == source_before, "Failed refill retained stream caches");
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
    // The uncached traversal visits the same nodes for both runs. With
    // one worker, only the lifetime of the target RHS should differ.
    const auto count_rows = [&] {
        allocation::only_bytes = species.nodes.size() * sizeof(double);
        allocation::count = 0;
        allocation::counting = true;
        const auto block = single->score(moves);
        allocation::counting = false;
        allocation::only_bytes = 0;
        check(block.values == serial.values, "Target RHS reuse changed the ordinary scores");
        return allocation::count;
    };
    const auto reused = count_rows();
    {
        MemoryPlan plan;
        plan.limit = std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        check(count_rows() == reused + moves.size() - 1, "Expected one reusable target RHS for the serial cut");
        check(multi->score(moves).values == serial.values, "Memory-planned parallel cut changed the scores");
    }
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
    large_refills();
    outside_replay();
    replay_rows_and_retries();
    ordered_dot();
    weighted_targets();
    repeated_cut_dots();
    repeated_species_tips();
    mapped_cuts();
    routed_blocks();
    one_cut_uses_multiple_workers();
    check(checked > 1000, "Insufficient SPR placements checked");
    std::cout << checked << " signed SPR inspections\n";
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
