// Adapted from this repository's P06 reconciliation driver; no VeryFastTree code.
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <sys/resource.h>

namespace allocation {bool tracking=false;long count=0,fail=-1;}
void* operator new(std::size_t n) {
    if(allocation::tracking) {++allocation::count;if(allocation::fail==0) throw std::bad_alloc();if(allocation::fail>0)--allocation::fail;}
    if(void* p=std::malloc(n?n:1)) return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

using namespace aioi;
#if defined(AIOI_VFT_BUCKET_INSPECTION)
extern "C" void aioi_vft_cache_bucket_probe(std::size_t*) noexcept;
#endif
namespace {
std::uint64_t digest=1469598103934665603ull;
std::size_t checks=0;
void mix(std::uint64_t n) {digest^=n;digest*=1099511628211ull;}
void real(double x) {mix(std::bit_cast<std::uint64_t>(x));}
void expect(bool okay,const char* message) {++checks;if(!okay)throw std::runtime_error(message);}
void exact(double a,double b) {expect(std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b),"recovery bit mismatch");}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1)return "g"+std::to_string(a);
    const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";
}
struct Fixture {
    Tree species,gene;QualityResult quality;std::map<std::string,std::string> mapping;
    Fixture(unsigned ns,unsigned ng):species(parse_newick(balanced(0,ns)+";",true)),gene(parse_newick(balanced(0,ng)+";",false)) {
        for(unsigned i=0;i<ng;++i)mapping["g"+std::to_string(i)]="g"+std::to_string(i%ns);
        for(unsigned i=0;i<ns;++i)quality.species["g"+std::to_string(i)].detection=.8;
    }
    std::unique_ptr<UndatedDtl> model(bool transfer=true) const {return std::make_unique<UndatedDtl>(species,quality,mapping,DtlParameters{.02,transfer?.01:0.,.3});}
};
void consume(const ReconciliationScore& s) {real(s.log_unconditional);real(s.log_ascertainment_correction);real(s.log_likelihood);mix(s.bilinear_operations);}
void emit(const ReconciliationScore& s,const UndatedDtl& model) {
    consume(s);const auto c=model.cache_statistics();const auto l=model.linear_solver_statistics();
    std::cout<<"{\"score_bits\":["<<std::bit_cast<std::uint64_t>(s.log_unconditional)<<','<<std::bit_cast<std::uint64_t>(s.log_ascertainment_correction)<<','<<std::bit_cast<std::uint64_t>(s.log_likelihood)<<"],\"bilinear\":"<<s.bilinear_operations<<",\"cache\":[";
    bool first=true;for(auto n:{c.subtree_hits,c.raw_join_hits,c.joins,c.clears,c.entries,c.bytes,c.topology_builds,c.topology_reuses,c.metadata_entries,c.directional_hits,c.directional_stores,c.directional_evictions,c.directional_peak_bytes,c.lru_evictions}) {mix(n);if(!first)std::cout<<',';std::cout<<n;first=false;}
    std::cout<<"],\"solver\":[";first=true;for(auto n:{l.iterative,l.dense,l.triangular,l.max_iterations,l.structured}){mix(n);if(!first)std::cout<<',';std::cout<<n;first=false;}
    real(l.contraction_bound);std::cout<<','<<std::bit_cast<std::uint64_t>(l.contraction_bound)<<"]}\n";
}
template<class Producer> void scan(Producer& producer,const UndatedDtl& model,unsigned count) {
    unsigned seen=0;
    while(seen<count&&producer.next()) {
        const auto view=producer.view();for(double eta:{0.,.37,1.})emit(model.evaluate(view,eta),model);
        if(seen==2) {expect(producer.next(),"missing skipped proposal");bool caught=false;try{view.tree();}catch(const Error&){caught=true;}expect(caught,"view survived producer advance");}
        ++seen;
    }
    expect(seen>3,"insufficient proposals");
}
void verify() {
    for(unsigned ns:{1,2,4,16,32,64,128,1000}) {
        const unsigned ng=ns==1000?64:std::min(128u,std::max(8u,ns*2));Fixture f(ns,ng);
        for(bool transfer:{false,true})for(const auto limits:{InsideCacheLimits{0,0},InsideCacheLimits{8192,3},InsideCacheLimits{}}) {
            InsideCacheBudget budget(limits);auto model=f.model(transfer);
            std::cout<<"{\"case\":\"matrix\",\"species\":"<<ns<<",\"genes\":"<<ng<<",\"transfer\":"<<transfer<<",\"cache_bytes\":"<<limits.bytes<<"}\n";
            for(double eta:{0.,.37,1.,.37})emit(model->evaluate(f.gene,eta),*model);
            const auto leaf=model->leaf("g0"),joined=model->join(leaf,leaf);
            for(const auto* inside:{&leaf,&joined}) {for(auto n:inside->counts)mix(n);for(auto x:inside->values)real(x);real(inside->log_scale);}
            if(ns<=16) {
                UndatedDtl independent(f.species,f.quality,f.mapping,{.02,transfer?.01:0.,.3},"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
                const auto a=model->evaluate(f.gene,.37),b=independent.evaluate(f.gene,.37);
                expect(a.log_likelihood==b.log_likelihood||std::abs(a.log_likelihood-b.log_likelihood)<=1e-9,"independent replay mismatch");
            }
        }
    }
    Fixture f(32,64);
    for(const auto limits:{InsideCacheLimits{0,0},InsideCacheLimits{8192,3},InsideCacheLimits{}}) {
        InsideCacheBudget budget(limits);auto model=f.model();
        {NniCandidates p(f.gene);scan(p,*model,12);}
        {SprCandidates p(f.gene,3);scan(p,*model,12);}
        {RootCacheBudget rb(model.get(),{1024*1024,64});RootInsideReuse reuse(model.get(),f.gene);RootCandidates p(f.gene);scan(p,*model,16);}
        auto edited=f.gene;for(auto& node:edited.nodes)node.length=.123;emit(model->evaluate(edited,.37),*model);
        for(auto& node:edited.nodes)if(node.label=="g0")node.label="g1";emit(model->evaluate(edited,.37),*model);
        emit(model->evaluate(f.gene,.37),*model);
        auto generation=model->with_parameters({.03,0.,.2});model.reset();emit(generation->evaluate(f.gene,.37),*generation);
    }
    {
        auto model=f.model();for(double eta:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
            bool caught=false;try{model->evaluate(f.gene,eta);}catch(const Error& e){caught=true;std::cout<<"{\"error\":\""<<e.what()<<"\",\"code\":"<<static_cast<int>(e.code())<<"}\n";}expect(caught,"invalid eta accepted");
        }
        const auto nonbinary=parse_newick("(g0,g1,g2);",false);bool caught=false;
        try{model->evaluate(nonbinary,.37);}catch(const Error& e){caught=true;std::cout<<"{\"error\":\""<<e.what()<<"\",\"code\":"<<static_cast<int>(e.code())<<"}\n";}expect(caught,"nonbinary accepted");
        emit(model->evaluate(f.gene,.37),*model);
    }
    std::cout<<"{\"status\":\"passed\",\"checks\":"<<checks<<",\"checksum\":"<<digest<<",\"hash\":"<<digest<<"}\n";
}
#include "reference_budget.hpp"
void failure_audit() {
    Fixture f(4,8);
    for(const auto limits:{InsideCacheLimits{0,0},InsideCacheLimits{8192,3},InsideCacheLimits{}}) {
        InsideCacheBudget budget(limits);auto expected_model=f.model();const auto expected=expected_model->evaluate(f.gene,.37);
        auto counted=f.model();allocation::count=0;allocation::tracking=true;counted->evaluate(f.gene,.37);allocation::tracking=false;
        const auto n=allocation::count;unsigned recovered=0;
        for(long point=0;point<n;++point) {
            auto model=f.model();allocation::fail=point;allocation::tracking=true;bool caught=false;
            try{model->evaluate(f.gene,.37);}catch(const std::bad_alloc&){caught=true;}
            allocation::tracking=false;allocation::fail=-1;expect(caught,"allocation failure point missed");
            const auto s=model->evaluate(f.gene,.37);exact(s.log_unconditional,expected.log_unconditional);exact(s.log_ascertainment_correction,expected.log_ascertainment_correction);exact(s.log_likelihood,expected.log_likelihood);++recovered;
        }
        std::cout<<"{\"cache_bytes\":"<<limits.bytes<<",\"cold_allocations\":"<<n<<",\"bad_alloc_recoveries\":"<<recovered<<"}\n";
    }
}
struct Cell {unsigned ns=32,ng=64,calls=30;double eta=.37;bool transfer=true,warm=false,roots=false,nni=false;InsideCacheLimits limits{0,0};};
Cell cell(const std::string& name) {
    Cell c;if(name=="tiny_dl"){c.ns=4;c.ng=8;c.calls=2000;c.eta=0;c.transfer=false;}
    else if(name=="tiny_dtlx"){c.ns=4;c.ng=8;c.calls=2000;}
    else if(name=="medium_dtlx"){}
    else if(name=="large_dtlx"){c.ns=128;c.ng=128;c.calls=4;c.limits={8192,3};}
    else if(name=="boundary_one")c.eta=1;
    else if(name=="warm_dtlx"){c.calls=20000;c.warm=true;c.limits={};}
    else if(name=="root_dtlx"){c.calls=4;c.roots=true;c.limits={};}
    else if(name=="cache_nni_64"){c.ns=32;c.ng=64;c.calls=4;c.nni=true;c.limits={};}
    else if(name=="cache_nni_256"){c.ns=128;c.ng=256;c.calls=2;c.nni=true;c.limits={};}
    else if(name=="cache_nni_1000"){c.ns=1000;c.ng=256;c.calls=1;c.nni=true;c.limits={};}
    else if(name=="cache_roots_256"){c.ns=128;c.ng=256;c.calls=2;c.roots=true;c.limits={};}
    else throw std::runtime_error("unknown cell");return c;
}
double cpu() {rusage u{};getrusage(RUSAGE_SELF,&u);return u.ru_utime.tv_sec+u.ru_utime.tv_usec/1e6+u.ru_stime.tv_sec+u.ru_stime.tv_usec/1e6;}
void timed(const std::string& name,bool allocations,unsigned multiplier=1,bool report=true) {
    const auto start=std::chrono::steady_clock::now();const auto cpu_start=cpu();auto c=cell(name);c.calls*=multiplier;Fixture f(c.ns,c.ng);InsideCacheBudget budget(c.limits);auto model=f.model(c.transfer);
    if(c.warm)model->evaluate(f.gene,c.eta);
    const auto ready=std::chrono::steady_clock::now();const auto cpu_ready=cpu();
    allocation::count=0;allocation::tracking=allocations;
    for(unsigned i=0;i<c.calls;++i) {
        if(c.roots) {RootInsideReuse reuse(model.get(),f.gene);RootCandidates roots(f.gene);unsigned n=0;while(n<64&&roots.next()){consume(model->evaluate(roots.view(),c.eta));++n;}}
        else if(c.nni) {NniCandidates candidates(f.gene);unsigned n=0;while(n<128&&candidates.next()){consume(model->evaluate(candidates.view(),c.eta));++n;}}
        else consume(model->evaluate(f.gene,c.eta));
    }
    allocation::tracking=false;const auto end=std::chrono::steady_clock::now();const auto cpu_end=cpu();rusage usage{};getrusage(RUSAGE_SELF,&usage);
    const auto s=model->cache_statistics();
    if(!report)return;
    std::cout<<std::setprecision(17)<<"{\"cell\":\""<<name<<"\",\"calls\":"<<c.calls<<",\"setup_seconds\":"<<std::chrono::duration<double>(ready-start).count()<<",\"kernel_seconds\":"<<std::chrono::duration<double>(end-ready).count()<<",\"warmups\":1,\"samples_seconds\":["<<std::chrono::duration<double>(end-ready).count()<<"]"<<",\"setup_cpu_seconds\":"<<cpu_ready-cpu_start<<",\"kernel_cpu_seconds\":"<<cpu_end-cpu_ready<<",\"cpu_seconds\":"<<cpu_end-cpu_start<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"working_bytes\":"<<model->working_memory_bytes()<<",\"allocations\":"<<allocation::count<<",\"joins\":"<<s.joins<<",\"subtree_hits\":"<<s.subtree_hits<<",\"raw_hits\":"<<s.raw_join_hits<<",\"checksum\":"<<digest<<",\"hash\":"<<digest<<"}\n";
}
}
int main(int argc,char** argv) {try {
    if(argc==2&&std::string(argv[1])=="verify")verify();
    else if(argc==2&&std::string(argv[1])=="failure")failure_audit();
    else if(argc==2&&(std::string(argv[1])=="budget"||std::string(argv[1])=="budget-shrink"))budget_shrink();
    else if((argc==3||argc==4)&&(std::string(argv[1])=="time"||std::string(argv[1])=="allocations")) {
        const auto multiplier=argc==4?static_cast<unsigned>(std::stoul(argv[3])):1;
        timed(argv[2],false,multiplier,false);digest=1469598103934665603ull;
        timed(argv[2],std::string(argv[1])=="allocations",multiplier);
    }
    else return 2;return 0;
}catch(const std::exception& e){allocation::tracking=false;std::cerr<<e.what()<<'\n';return 1;}}
