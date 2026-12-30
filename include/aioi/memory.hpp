#pragma once
#include "aioi/input.hpp"
#include <cstdint>
#include <optional>

namespace aioi {
std::size_t parse_memory_size(const std::string&);
std::optional<std::size_t> process_resident_bytes();
std::size_t process_peak_bytes();
// Hashes select buckets only; full mask columns resolve every collision.
std::size_t count_sequence_patterns(const Alignment&,std::uint64_t fingerprint_mask=~std::uint64_t{0});
struct MemoryRequest {
    std::size_t limit=0,resident=0,sequences=0,patterns=0,states=0,categories=0,species_nodes=0;
    bool infer=false,optimize_branches=false,root_diagnostics=false;
    std::size_t root_ceiling=512*1024*1024,inside_ceiling=256*1024*1024;
    std::size_t root_entry_ceiling=32768,inside_entry_ceiling=16384;
};
struct MemoryPlan {
    std::size_t limit=0,resident=0,safety=0,fixed=0,sequence=0,reconciliation=0,profile=0;
    std::size_t patterns=0,block_patterns=0,root_cache=0,inside_cache=0,planned_peak=0;
    std::size_t root_entries=0,inside_entries=0;
    bool streaming=false,auto_cache_enlarged=false;
    std::size_t support_peak=0;
    std::string json() const;
};
MemoryPlan plan_memory(const MemoryRequest&);
// Analysis-local planning/admission and RSS observation. This does not install
// an OS hard RSS limit or replace the allocator. No policy is active by default.
class MemoryBudget {
public:
    explicit MemoryBudget(MemoryPlan);
    ~MemoryBudget();
    MemoryBudget(const MemoryBudget&)=delete;
    MemoryBudget& operator=(const MemoryBudget&)=delete;
    const MemoryPlan& plan() const {return plan_;}
    void check() const;
    void check_peak() const;
    // Post-search work replaces released workspace. Its baseline includes
    // everything still resident, including caches and earlier reports.
    void admit_support(std::size_t baseline,std::size_t additional) const;
    // Bytes available for optional storage beyond the plan and its RSS reserve.
    std::size_t optional_workspace_bytes(std::size_t ceiling) const;
    static const MemoryBudget* current() noexcept;
    static void poll();
    // Standalone check of regular files, streaming all .gz members to count
    // decoded bytes. FIFOs, devices and other nonregular inputs are deferred
    // to the reader. The CLI enforces the limit as it reads each input.
    static void preflight_input(std::size_t limit,const ValidationOptions&);
private:
    mutable MemoryPlan plan_;
    MemoryBudget* previous_;
    mutable std::size_t polls_=0;
    static thread_local MemoryBudget* active_;
};
}
