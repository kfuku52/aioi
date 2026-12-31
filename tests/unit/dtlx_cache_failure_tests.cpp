// Exercise interrupted LRU insertions and recovery on the same model object.
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include "aioi/search.hpp"
#include "aioi/detail/transfer_handoff.hpp"
#include <atomic>
#include <thread>
#include <bit>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
namespace allocation {bool tracking=false;long count=0,fail=-1;}
namespace allocation {
std::atomic_bool fail_worker=false;
const auto coordinator=std::this_thread::get_id();
std::size_t row_size=0,rows=0;
}
void* operator new(std::size_t n) {
    if(n==513*sizeof(double) && allocation::fail_worker &&
       std::this_thread::get_id()!=allocation::coordinator && allocation::fail_worker.exchange(false))
        throw std::bad_alloc();
    if(allocation::tracking) {
        ++allocation::count;
        if(n==allocation::row_size) ++allocation::rows;
        if(allocation::fail==0) throw std::bad_alloc();
        if(allocation::fail>0) --allocation::fail;
    }
    if(auto p=std::malloc(n?n:1)) return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1)return "g"+std::to_string(a);auto m=(a+b)/2;
    return "("+balanced(a,m)+","+balanced(m,b)+")";
}
void check_triangular_rows() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,17)+";",true);
    QualityResult quality;
    for(const auto& s:species.leaf_labels()) quality.species[s].detection=.81;
    UndatedDtl model(species,quality,{{"a","g0"},{"b","g16"}},{.09,0.,.2});
    const auto u=model.leaf("a"),v=model.leaf("b");
    const auto expected=model.join(u,v); // Warm the public join's recipient scratch.
    const auto check=[&](auto produce,const Inside& original) {
        allocation::row_size=species.nodes.size()*sizeof(double);
        allocation::rows=0;
        allocation::count=0;
        allocation::tracking=true;
        const auto result=produce();
        allocation::tracking=false;
        allocation::row_size=0;
        if(allocation::rows!=1) throw std::runtime_error("Expected one owned row per triangular solve");
        if(result.values!=original.values || result.log_scale!=original.log_scale ||
           result.counts!=original.counts || result.values.data()==original.values.data())
            throw std::runtime_error("Triangular result lost independent ownership or changed on retry");
    };
    check([&]{return model.leaf("a");},u);
    check([&]{return model.join(u,v);},expected);
    const auto allocations=allocation::count;
    for(long point=0;point<allocations;++point) {
        allocation::fail=point;
        allocation::tracking=true;
        bool failed=false;
        try {model.join(u,v);}
        catch(const std::bad_alloc&) {failed=true;}
        allocation::tracking=false;
        allocation::fail=-1;
        if(!failed) throw std::runtime_error("Missed triangular join allocation fault");
        check([&]{return model.join(u,v);},expected);
    }
    auto negative=u;
    for(auto& x:negative.values) x=-x;
    bool rejected=false;
    try {model.join(negative,v);}
    catch(const Error& error) {rejected=error.code()==ExitCode::numerical;}
    if(!rejected) throw std::runtime_error("Negative triangular inside value accepted");
    check([&]{return model.join(u,v);},expected);

    // A manually supplied graph can visit one tip twice and omit another
    // even when its postorder has exactly as many entries as there are nodes.
    auto repeated=parse_newick("(g0,g1);",true);
    auto& tips=repeated.nodes[repeated.root].children;
    tips[1]=tips[0];
    UndatedDtl graph(repeated,quality,{{"a","g0"},{"b","g1"}},{.09,0.,.2});
    const auto omitted=graph.leaf("b");
    if(omitted.values!=std::vector<double>(repeated.nodes.size(),0.))
        throw std::runtime_error("Unvisited slot retained its triangular RHS");
}
// Keep canonical entries disabled so every node of the first root has exactly
// one directional store, including after the interrupted evaluation is retried.
void check_direction_allocation_recovery() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,4)+";",true),gene=parse_newick(balanced(0,16)+";",false);
    QualityResult q;std::map<std::string,std::string> mapping;
    for(const auto& s:species.leaf_labels())q.species[s].detection=1.;
    for(unsigned i=0;i<16;++i)mapping["g"+std::to_string(i)]="g"+std::to_string(i%4);
    const DtlParameters rates{.02,.01,.3};
    InsideCacheBudget no_canonical({0,0});
    UndatedDtl oracle(species,q,mapping,rates);
    RootCandidates roots(gene);if(!roots.next())throw std::runtime_error("Missing fault-test root");
    const auto first=roots.tree();if(!roots.next())throw std::runtime_error("Missing next fault-test root");
    const auto next=roots.tree();
    const auto expected=oracle.evaluate(first,0),later=oracle.evaluate(next,0);
    const auto run=[&](long point) {
        auto model=oracle.with_parameters(rates);
        model->evaluate(first,0);
        RootCacheBudget limits(model.get(),{2*1024*1024,128});
        RootInsideReuse reuse(model.get(),first);
        allocation::count=0;allocation::fail=point;allocation::tracking=true;
        bool threw=false;
        try {model->evaluate(first,0);} catch(const std::bad_alloc&) {threw=true;}
        allocation::tracking=false;allocation::fail=-1;
        const long count=allocation::count;
        if(threw!=(point>=0))throw std::runtime_error("Unexpected direction allocation result");
        const auto same=model->evaluate(first,0);
        const auto stats=model->cache_statistics();
        if(same.log_likelihood!=expected.log_likelihood || stats.directional_stores!=first.nodes.size()-1 ||
           stats.directional_evictions || stats.directional_peak_bytes>2*1024*1024 ||
           model->evaluate(next,0).log_likelihood!=later.log_likelihood)
            throw std::runtime_error("Interrupted direction insertion lost a score or a retained entry");
        return count;
    };
    const long allocations=run(-1);
    for(long point=0;point<allocations;++point)run(point);
}
void check_handoff_allocation_recovery() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,257)+";",true);
    const auto gene=parse_newick(balanced(0,4096)+";",false);
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    for(const auto& s:species.leaf_labels()) quality.species[s].detection=.95;
    for(unsigned i=0;i<4096;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i%257);
    const DtlParameters rates{.13,.002,.2};
    UndatedDtl model(species,quality,mapping,rates);
    auto oracle=model.with_parameters(rates);
    unsigned used=1;
    detail::TransferHandoff plan(gene,model,8,used);
    plan.score(0.);
    oracle->evaluate(gene,0.);
    // Fail a dense row on a worker after launch. All lanes must join and
    // the same charged value must fall back on the untouched scalar LRU.
    allocation::fail_worker=true;
    const auto got=plan.score(.2);
    const auto ref=oracle->evaluate(gene,.2);
    if(allocation::fail_worker || used!=8 || got.log_likelihood!=ref.log_likelihood ||
       got.bilinear_operations!=ref.bilinear_operations ||
       model.cache_statistics().bytes!=oracle->cache_statistics().bytes ||
       plan.score(.5).log_likelihood!=oracle->evaluate(gene,.5).log_likelihood)
        throw std::runtime_error("Handoff failed to recover after a worker allocation fault");
}
// Repeated blocks keep this small while exercising the real eight-lane graph.
// After the first trial the retained constants leave empty leading levels.
void check_handoff_levels() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,257)+";",true);
    const auto gene=parse_newick(balanced(0,4096)+";",false);
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    for(const auto& s:species.leaf_labels()) quality.species[s].detection=.95;
    for(unsigned i=0;i<4096;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i%256);
    const DtlParameters rates{.13,.002,.2};
    UndatedDtl model(species,quality,mapping,rates);
    auto oracle=model.with_parameters(rates);
    unsigned used=1;
    detail::TransferHandoff plan(gene,model,8,used);
    const auto trial=[&](double eta,unsigned width,bool shared) {
        used=1;
        const auto got=plan.score(eta);
        const auto ref=oracle->evaluate(gene,eta);
        const auto a=model.cache_statistics(),b=oracle->cache_statistics();
        if(used!=width || got.log_unconditional!=ref.log_unconditional ||
           got.log_ascertainment_correction!=ref.log_ascertainment_correction ||
           got.log_likelihood!=ref.log_likelihood ||
           (shared ? got.bilinear_operations>=ref.bilinear_operations :
                     got.bilinear_operations!=ref.bilinear_operations) ||
           a.bytes!=b.bytes || a.entries!=b.entries || a.subtree_hits!=b.subtree_hits ||
           a.lru_evictions!=b.lru_evictions)
            throw std::runtime_error("Handoff level changed dispatch, likelihood, work or scalar LRU");
    };
    trial(0.,1,false);
    trial(.2,8,true);
    trial(.55,8,true);
    trial(.2,1,false);
    // Fault a later generation with a populated cache and recycled slots.
    allocation::fail_worker=true;
    trial(.37,8,false);
    if(allocation::fail_worker) throw std::runtime_error("Missed warm handoff worker fault");
    trial(.73,1,false);
    detail::TransferHandoff::RateTrials cold(gene,model,8,used);
    allocation::fail_worker=true;
    if(cold.score({.12,.001,.21},.11) || allocation::fail_worker || cold.enabled())
        throw std::runtime_error("Failed rate generation was retained");
    trial(.15,1,false);
}
int main() {try {
    check_triangular_rows();
    check_handoff_levels();
    check_handoff_allocation_recovery();
    check_direction_allocation_recovery();
    using namespace aioi;
    const auto species=parse_newick(balanced(0,32)+";",true),gene=parse_newick(balanced(0,64)+";",false);
    QualityResult quality;std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<32;++i)quality.species["g"+std::to_string(i)].detection=.8;
    for(unsigned i=0;i<64;++i)mapping["g"+std::to_string(i)]="g"+std::to_string(i%32);
    auto make=[&]() {auto m=std::make_unique<UndatedDtl>(species,quality,mapping,DtlParameters{.02,.01,.3});m->evaluate(gene,.3);return m;};
    NniCandidates candidates(gene);
    if(!candidates.next())throw std::runtime_error("Missing topology fault candidate");
    const auto changed=candidates.tree();
    long total=0;unsigned recovered=0;
    for(bool topology:{false,true}) {
        // The entry-only expansion activates in-place plan updates even though
        // the byte ceiling is smaller than the default. Fail each allocation
        // during that first topology edit, then reuse the same backend.
        InsideCacheBudget budget(topology?InsideCacheLimits{8*1024*1024,16384}:InsideCacheLimits{});
        const auto& target=topology?changed:gene;const double eta=topology?.3:.6;
        auto expected_model=make();const auto expected=expected_model->evaluate(target,eta);
        auto counted=make();allocation::count=0;allocation::tracking=true;counted->evaluate(target,eta);allocation::tracking=false;
        const auto count=allocation::count;total+=count;
        for(long point=0;point<count;++point) {
            auto model=make();allocation::fail=point;allocation::tracking=true;bool caught=false;
            try {model->evaluate(target,eta);}catch(const std::bad_alloc&) {caught=true;}
            allocation::tracking=false;allocation::fail=-1;
            if(!caught)throw std::runtime_error("Fault point missed");
            const auto result=model->evaluate(target,eta);
            if(std::bit_cast<std::uint64_t>(result.log_likelihood)!=std::bit_cast<std::uint64_t>(expected.log_likelihood))
                throw std::runtime_error("Interrupted insertion changed recovered likelihood");
            {InsideCacheBudget small({8192,3});model->evaluate(gene,.37);}
            {InsideCacheBudget zero({0,0});model->evaluate(gene,.3);}
            model->evaluate(target,eta);++recovered;
        }
    }
    std::cout<<"{\"allocations\":"<<total<<",\"recoveries\":"<<recovered<<"}\n";
}catch(const std::exception& error) {allocation::tracking=false;std::cerr<<error.what()<<'\n';return 1;}}
