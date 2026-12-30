#include "aioi/memory.hpp"
#include "workspace_memory.hpp"
#include "aioi/detail/gzip.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <charconv>
#include <cstdio>
#include <fstream>
#include <limits>
#include <new>
#include <optional>
#include <sstream>
#include <unordered_map>
#include <sys/resource.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach/mach.h>
#endif

namespace aioi {
#if defined(__linux__)
namespace {
std::uint64_t cgroup_available(std::uint64_t available) {
    // sysconf can report the host's free pages inside a container.
    std::ifstream groups("/proc/self/cgroup");
    std::string line;
    while(std::getline(groups,line)) {
        const auto begin=line.find(':');
        if(begin==line.npos) continue;
        const auto end=line.find(':',begin+1);
        if(end==line.npos) continue;
        const bool unified=line.starts_with("0::");
        if(!unified && (","+line.substr(begin+1,end-begin-1)+",").find(",memory,")==line.npos) continue;
        const auto read=[&](std::string_view group,bool usage)->std::optional<std::string> {
            std::string path=unified?"/sys/fs/cgroup":"/sys/fs/cgroup/memory";
            path+=group;
            if(unified) path+=usage?"/memory.current":"/memory.max";
            else path+=usage?"/memory.usage_in_bytes":"/memory.limit_in_bytes";
            std::ifstream input(path);
            if(!input) return std::nullopt;
            std::string value;
            input>>value;
            return value;
        };
        available=detail::cgroup_headroom(available,std::string_view(line).substr(end+1),read);
    }
    return available;
}
}
#endif
// A snapshot for optional storage. The caller still handles allocation failure.
std::uint64_t detail::available_workspace_bytes() {
#if defined(__APPLE__)
    const auto host=mach_host_self();
    vm_statistics64_data_t stats{};
    mach_msg_type_number_t count=HOST_VM_INFO64_COUNT;
    const auto status=host_statistics64(host,HOST_VM_INFO64,reinterpret_cast<host_info64_t>(&stats),&count);
    mach_port_deallocate(mach_task_self(),host);
    if(status==KERN_SUCCESS)
        return (std::uint64_t{stats.free_count}+stats.inactive_count)*vm_page_size;
#elif defined(__linux__)
    const auto pages=sysconf(_SC_AVPHYS_PAGES),bytes=sysconf(_SC_PAGESIZE);
    if(pages<=0 || bytes<=0) return 0;
    const auto page_bytes=static_cast<std::uint64_t>(bytes);
    auto available=static_cast<std::uint64_t>(pages)*page_bytes;
    try {available=cgroup_available(available);}
    catch(const std::bad_alloc&) {return 0;}
    struct rlimit limit{};
    if(getrlimit(RLIMIT_AS,&limit)!=0) return 0;
    if(limit.rlim_cur==RLIM_INFINITY) return available;
    // The first statm field counts virtual pages, including nonresident mappings.
    auto* statm=std::fopen("/proc/self/statm","r");
    if(!statm) return 0;
    unsigned long long mapped_pages=0;
    const auto fields=std::fscanf(statm,"%llu",&mapped_pages);
    std::fclose(statm);
    if(fields!=1) return 0;
    return workspace_headroom(available,limit.rlim_cur,mapped_pages,page_bytes);
#endif
    return 0;
}

namespace {
constexpr std::size_t MiB=1024*1024;
std::size_t mul(std::size_t a,std::size_t b) {
    if(b&&a>std::numeric_limits<std::size_t>::max()/b) throw Error(ExitCode::resource,"Memory estimate exceeds addressable size");
    return a*b;
}
std::size_t add(std::size_t a,std::size_t b) {
    if(a>std::numeric_limits<std::size_t>::max()-b) throw Error(ExitCode::resource,"Memory estimate exceeds addressable size");
    return a+b;
}
}
std::size_t parse_memory_size(const std::string& text) {
    auto end=text.find_first_not_of("0123456789");
    if(end==std::string::npos) end=text.size();
    std::uint64_t count=0;
    const auto result=std::from_chars(text.data(),text.data()+end,count);
    if(!end||result.ec!=std::errc{}||result.ptr!=text.data()+end||!count) invalid("memory-limit requires a positive integer with B, KiB, MiB, GiB or TiB");
    const auto unit=text.substr(end);std::size_t scale=1;
    if(unit.empty()||unit=="B") {}
    else if(unit=="KiB") scale=1024;
    else if(unit=="MiB") scale=MiB;
    else if(unit=="GiB") scale=1024*MiB;
    else if(unit=="TiB") scale=mul(1024,1024*MiB);
    else invalid("Unknown memory-limit unit; use B, KiB, MiB, GiB or TiB");
    if(count>std::numeric_limits<std::size_t>::max()/scale) invalid("memory-limit exceeds addressable size");
    return static_cast<std::size_t>(count)*scale;
}
std::optional<std::size_t> process_resident_bytes() {
#ifdef __APPLE__
    mach_task_basic_info_data_t info{};mach_msg_type_number_t count=MACH_TASK_BASIC_INFO_COUNT;
    if(task_info(mach_task_self(),MACH_TASK_BASIC_INFO,reinterpret_cast<task_info_t>(&info),&count)!=KERN_SUCCESS) return {};
    return static_cast<std::size_t>(info.resident_size);
#elif defined(__linux__)
    std::ifstream in("/proc/self/statm");std::size_t size=0,pages=0;const auto page=sysconf(_SC_PAGESIZE);
    if(!(in>>size>>pages)||page<=0) return {};
    return mul(pages,static_cast<std::size_t>(page));
#else
    return {};
#endif
}
std::optional<std::size_t> detail::linux_peak_bytes(std::istream& status) {
    constexpr std::string_view field="VmHWM:";
    std::string line;
    while(std::getline(status,line)) {
        if(!line.starts_with(field)) continue;
        const auto begin=line.find_first_not_of(" \t",field.size());
        if(begin==line.npos) return {};
        std::size_t kib=0;
        const char* end=line.data()+line.size();
        const auto [ptr,ec]=std::from_chars(line.data()+begin,end,kib);
        if(ec!=std::errc{} || !kib || kib>std::numeric_limits<std::size_t>::max()/1024) return {};
        const std::string_view suffix(ptr,end);
        const auto unit=suffix.find_first_not_of(" \t");
        if(unit==0 || unit==suffix.npos || suffix.substr(unit,2)!="kB" ||
           suffix.find_first_not_of(" \t\r",unit+2)!=suffix.npos) return {};
        return kib*1024;
    }
    return {};
}
std::size_t process_peak_bytes() {
#ifdef __linux__
    // VmHWM follows the current address space. ru_maxrss can still include
    // the launcher's resident pages at fork even after a successful exec.
    std::ifstream status("/proc/self/status");
    if(const auto peak=detail::linux_peak_bytes(status)) return *peak;
#endif
    rusage usage{};if(getrusage(RUSAGE_SELF,&usage)) return 0;
    auto bytes=static_cast<std::size_t>(usage.ru_maxrss);
#ifndef __APPLE__
    bytes=mul(bytes,1024);
#endif
    return bytes;
}
std::size_t count_sequence_patterns(const Alignment& alignment,std::uint64_t fingerprint_mask) {
    // Count patterns before the block plan exists. Each distinct column
    // can create a hash node, bucket storage and an index vector.
    if(const auto* budget=MemoryBudget::current())
        budget->admit_support(process_resident_bytes().value_or(budget->plan().resident),
            add(mul(alignment.sites,192),mul(alignment.masks.size(),16)));
    std::vector<const std::vector<std::uint64_t>*> rows;
    for(const auto& [label,masks]:alignment.masks) { (void)label;rows.push_back(&masks); }
    std::unordered_map<std::uint64_t,std::vector<std::size_t>> buckets;
    std::size_t patterns=0;
    for(std::size_t site=0;site<alignment.sites;++site) {
        std::uint64_t hash=1469598103934665603ULL;
        for(const auto* row:rows) {hash^=row->at(site);hash*=1099511628211ULL;}
        auto& bucket=buckets[hash&fingerprint_mask];bool found=false;
        for(auto previous:bucket) {
            found=std::all_of(rows.begin(),rows.end(),[&](const auto* row) {return (*row)[site]==(*row)[previous];});
            if(found) break;
        }
        if(!found) {bucket.push_back(site);++patterns;}
    }
    return patterns;
}
MemoryPlan plan_memory(const MemoryRequest& r) {
    if(!r.limit||!r.sequences||!r.patterns||!r.states||!r.categories) invalid("Memory planning requires positive limit and alignment dimensions");
    MemoryPlan p;p.limit=r.limit;p.resident=r.resident;p.patterns=r.patterns;
    p.safety=std::max(16*MiB,r.limit/8);
    const auto nodes=add(mul(r.sequences,2),1);
    // Full retained native inside/outside rows, scalers, and the concurrently
    // live BEAGLE workspace on the small-family path. Final verification runs
    // after search releases its workspace and uses this same block ceiling.
    const bool edges=r.infer&&r.optimize_branches;
    const bool shared=edges&&r.sequences>=1000;
    const auto row_nodes=edges?add(mul(nodes,shared?2:3),r.sequences):nodes;
    auto per_pattern=mul(mul(row_nodes,r.categories),mul(add(r.states,1),sizeof(double)));
    if(r.sequences>=1000) per_pattern=add(per_pattern,sizeof(double)); // BEAGLE log-scale group
    if(edges) per_pattern=add(per_pattern,mul(nodes,sizeof(std::size_t)));
    const auto matrices=mul(mul(mul(nodes,r.categories),mul(r.states,r.states)),24);
    p.profile=edges?mul(mul(mul(r.patterns,r.categories),add(mul(r.states,3),3)),16):0;
    if(r.species_nodes) {
        p.reconciliation=add(mul(mul(r.species_nodes,r.species_nodes),80),mul(mul(r.species_nodes,nodes),48));
        p.reconciliation=add(p.reconciliation,mul(add(r.species_nodes,nodes),8192));
    }
    auto auxiliary=add(mul(mul(r.sequences,r.patterns),24),mul(r.sequences,8192));
    auxiliary=add(auxiliary,add(mul(r.patterns,4096),16*MiB));
    p.fixed=add(add(add(add(r.resident,p.safety),auxiliary),p.reconciliation),add(p.profile,matrices));
    if(p.fixed>=r.limit||per_pattern>r.limit-p.fixed)
        throw Error(ExitCode::resource,"memory-limit is below the estimated mandatory input/model and one-pattern workspace; increase the limit");
    const auto available=r.limit-p.fixed;
    const auto root_target=r.species_nodes&&r.root_diagnostics?r.root_ceiling:0;
    const auto inside_target=r.species_nodes?r.inside_ceiling:0;
    const auto target=add(root_target,mul(inside_target,2));
    const auto full=mul(r.patterns,per_pattern);
    std::size_t cache_available=0;
    if(full<=available) {p.block_patterns=r.patterns;cache_available=available-full;}
    else {
        // Prefer a large site block to an unbounded cache. Reserve at most an
        // eighth of workspace headroom for the validated cache expansion.
        cache_available=std::min(target,available/8);
        p.block_patterns=std::min(r.patterns,(available-cache_available)/per_pattern);
        if(!p.block_patterns) {cache_available=0;p.block_patterns=available/per_pattern;}
        if(p.block_patterns>=64) p.block_patterns-=p.block_patterns%64;
        // Keep the same number of blocks, but choose equal shapes when the
        // pattern count permits it. A 192+64 tail would otherwise rebuild
        // both workspaces; 128+128 can reuse one backend and its matrices.
        const auto blocks=1+(r.patterns-1)/p.block_patterns;
        const auto uniform=1+(r.patterns-1)/blocks;
        if(r.patterns%uniform==0) p.block_patterns=uniform;
    }
    const auto allocation=std::min(cache_available,target);
    if(target) {
        // Avoid an overflowing multiplication for a very large explicit cap.
        const auto maximum_root=std::min(allocation,root_target);
        const auto share=static_cast<long double>(allocation)*static_cast<long double>(root_target)/static_cast<long double>(target);
        // Some targets use binary64 for long double. Bound the rounded share
        // before conversion/subtraction, including near SIZE_MAX.
        p.root_cache=share>=static_cast<long double>(maximum_root)?maximum_root:static_cast<std::size_t>(share);
        p.inside_cache=std::min(inside_target,(allocation-p.root_cache)/2);
        p.root_cache=std::min(root_target,p.root_cache);
        p.root_cache-=p.root_cache%1024;p.inside_cache-=p.inside_cache%1024;
    }
    p.sequence=mul(p.block_patterns,per_pattern);
    // Byte accounting remains authoritative. Keep entry ceilings independent
    // of the historical16KiB/entry CLI ratio so small species vectors can use
    // a tight byte budget effectively, within the validated4x entry maxima.
    p.root_entries=std::min(r.root_entry_ceiling,p.root_cache/512);
    p.inside_entries=std::min(r.inside_entry_ceiling,p.inside_cache/512);
    p.planned_peak=add(p.fixed,add(p.sequence,add(p.root_cache,mul(p.inside_cache,2))));
    p.streaming=p.block_patterns<r.patterns;
    p.auto_cache_enlarged=p.root_cache>128*MiB||p.inside_cache>64*MiB||p.root_entries>8192||p.inside_entries>4096;
    return p;
}
std::string MemoryPlan::json() const {
    std::ostringstream out;
    out<<"{\"policy\":\"planned_process_budget_with_RSS_checks\",\"hard_rss_enforcement\":false,\"limit_bytes\":"<<limit
       <<",\"baseline_resident_bytes\":"<<resident<<",\"safety_reserve_bytes\":"<<safety<<",\"fixed_estimate_bytes\":"<<fixed
       <<",\"sequence_workspace_estimate_bytes\":"<<sequence<<",\"reconciliation_estimate_bytes\":"<<reconciliation
       <<",\"edge_profile_estimate_bytes\":"<<profile<<",\"planned_peak_bytes\":"<<planned_peak
       <<",\"support_phase_peak_estimate_bytes\":"<<support_peak
       <<",\"patterns\":"<<patterns<<",\"site_block_patterns\":"<<block_patterns
       <<",\"site_streaming\":"<<(streaming?"true":"false")<<",\"auto_cache_enlarged\":"<<(auto_cache_enlarged?"true":"false")
       <<",\"root_cache_bytes\":"<<root_cache<<",\"inside_cache_bytes_per_backend\":"<<inside_cache
       <<",\"root_cache_entry_limit\":"<<root_entries<<",\"inside_cache_entry_limit\":"<<inside_entries
       <<",\"inside_active_backend_reservations\":2,\"rss_observation_available\":"<<(process_resident_bytes()?"true":"false")
       <<",\"observed_process_peak_bytes\":"<<process_peak_bytes()<<"}";
    return out.str();
}
thread_local MemoryBudget* MemoryBudget::active_=nullptr;
MemoryBudget::MemoryBudget(MemoryPlan plan):plan_(std::move(plan)),previous_(active_) {check();active_=this;}
MemoryBudget::~MemoryBudget() {active_=previous_;}
const MemoryBudget* MemoryBudget::current() noexcept {return active_;}
void MemoryBudget::check() const {
    if(const auto rss=process_resident_bytes();rss&&*rss>plan_.limit)
        throw Error(ExitCode::resource,"Process RSS exceeds memory-limit; no OS hard limit is installed by aioi");
}
void MemoryBudget::check_peak() const {
    check();
    if(process_peak_bytes()>plan_.limit)
        throw Error(ExitCode::resource,"Observed process peak exceeded memory-limit");
}
void MemoryBudget::admit_support(std::size_t baseline,std::size_t additional) const {
    const auto peak=add(add(baseline,plan_.safety),additional);
    if(peak>plan_.limit)
        throw Error(ExitCode::resource,"memory-limit cannot accommodate support workspace and reports");
    plan_.support_peak=std::max(plan_.support_peak,peak);
    plan_.planned_peak=std::max(plan_.planned_peak,peak);
}
std::size_t MemoryBudget::optional_workspace_bytes(std::size_t ceiling) const {
    if (plan_.planned_peak >= plan_.limit || plan_.safety >= plan_.limit) return 0;
    const auto resident = process_resident_bytes();
    const auto usable = plan_.limit - plan_.safety;
    if (!resident || *resident >= usable) return 0;
    return std::min({ceiling, plan_.limit - plan_.planned_peak, usable - *resident});
}
void MemoryBudget::poll() {if(active_&&((active_->polls_++&4095)==0)) active_->check();}
void MemoryBudget::preflight_input(std::size_t limit,const ValidationOptions& options) {
    const auto allowance=detail::input_byte_limit(limit,process_resident_bytes().value_or(0));
    const auto paths=detail::validation_input_paths(options);
    // Reject oversized plain inputs before inflating any gzip member.
    auto remaining=detail::remaining_after_plain_inputs(allowance,paths);
    for(const auto& path:paths)
        if(detail::gzip_path(path)) remaining-=detail::count_regular_gzip(path,remaining);
}
}
