// Measure C++ allocation requests in the sampler shared by evaluate and
// support. Only this test executable replaces new. The CLI retains its own
// allocator, sanitizer instrumentation and independent through-exit RSS test.
#include "aioi/event_decision.hpp"
#include "aioi/memory.hpp"
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string_view>

namespace {
// Each ancestor with 11..200 tips needs at least 64 KiB for its mapped
// string. Those strings alone require 6144 * sum(11..200) = 123156480
// bytes. Charge large requests cumulatively against the native 96 - 16 MiB.
constexpr std::size_t cap = 80 * 1024 * 1024;
struct AllocationLimit : std::bad_alloc {};
thread_local std::size_t* counter = nullptr;

struct CountRequests {
    explicit CountRequests(std::size_t& bytes) { counter = &bytes; }
    ~CountRequests() { counter = nullptr; }
};
}

void* operator new(std::size_t bytes) {
    if (counter && bytes >= 64 * 1024) {
        if (bytes > cap - *counter) throw AllocationLimit{};
        *counter += bytes;
    }
    if (auto* p = std::malloc(bytes ? bytes : 1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t bytes) { return ::operator new(bytes); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }

int main(int argc, char** argv) try {
    using namespace aioi;
    if (argc != 3) throw std::runtime_error("Expected the long-label fit and test mode");
    const std::string_view mode = argv[2];
    const auto run = parse_json(read_text(argv[1]));
    const auto& state = run.at("reconciliation_state");
    const auto species = parse_newick(state.at("species_tree").string(), true);
    const auto gene = parse_newick(state.at("gene_tree").string(), false);
    std::map<std::string,std::string> mapping;
    for (const auto& [tip,name] : state.at("mapping").object()) mapping[tip] = name.string();
    QualityResult quality;
    for (const auto& [name,value] : state.at("detection").object()) quality.species[name].detection = value.number();
    const DtlParameters rates{state.at("duplication").number(), state.at("transfer").number(), state.at("loss").number()};
    const auto& origin = state.at("origin").string();
    const bool condition = state.at("ascertainment").boolean();
    const double eta = state.at("eta").number();
    std::size_t requested = 0;
    if (mode == "expanded") {
        // Negative control with numeric caches off and reuse_inside=false.
        // This backend actually serializes the clades. Only our limit counts.
        InsideCacheBudget caches({0,0});
        UndatedDtl expanded(species, quality, mapping, rates, origin, condition, true, false);
        try {
            CountRequests count(requested);
            expanded.evaluate(gene, eta);
        } catch (const AllocationLimit&) {
            std::cout << "Expanded keys exceeded " << cap << " bytes\n";
            return 0;
        }
        throw std::runtime_error("Allocation check missed expanded ancestor keys");
    }

    std::optional<MemoryBudget> budget;
    if (mode == "budgeted") {
        const auto limit = parse_memory_size(run.at("memory").at("limit_bytes").dump());
        budget.emplace(plan_memory({limit, process_resident_bytes().value_or(0), mapping.size(),
                                    2, 4, 1, species.nodes.size()}));
    } else if (mode != "ordinary") {
        throw std::runtime_error("Unknown allocation check mode");
    }
    SupportedCalls result;
    {
        CountRequests count(requested);
        result = observable_support(species, quality, mapping, rates, origin, condition,
                                    gene, eta, 2, 0, nullptr, false, SupportedEvents::dtx);
    }
    const auto& outputs = run.at("outputs");
    if (result.events.dump() != outputs.at("observable_event_support").dump() ||
        result.losses.dump() != outputs.at("observable_loss_support").dump() ||
        result.sampling.dump() != outputs.at("support_sampling").dump())
        throw std::runtime_error("Allocation check changed long-label support");
    std::cout << mode << " support requested " << requested << " bytes in large allocations\n";
    return 0;
} catch (const AllocationLimit&) {
    std::cerr << "Long-label support exceeded the large allocation limit\n";
    return 1;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
