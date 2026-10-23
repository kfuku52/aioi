#include "aioi/input.hpp"
#include "aioi/derivation.hpp"
#include <array>
#include <memory>
// Test-only visibility: invoke the exact production implementation below.
#define private public
#include "aioi/reconciliation.hpp"
#undef private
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
#include P07_SOURCE

namespace allocation {bool tracking=false;long count=0,fail=-1;}
void* operator new(std::size_t n) {
    if(allocation::tracking) {++allocation::count;if(allocation::fail==0)throw std::bad_alloc();if(allocation::fail>0)--allocation::fail;}
    if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace p07 {
using namespace aioi;
std::uint64_t digest=1469598103934665603ull;
std::size_t checks=0;
void mix(std::uint64_t n){digest^=n;digest*=1099511628211ull;}
void real(double x){mix(std::bit_cast<std::uint64_t>(x));}
void expect(bool okay,const char* message){++checks;if(!okay)throw std::runtime_error(message);}
void exact(double a,double b){expect(std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b),"bit mismatch");}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1)return "g"+std::to_string(a);
    const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";
}
std::string comb(unsigned n) {
    std::string s="g0";for(unsigned i=1;i<n;++i)s="("+s+",g"+std::to_string(i)+")";return s;
}
Tree fixture_tree(unsigned n,bool chain,bool species) {
    if(!chain||n<=512)return parse_newick((chain?comb(n):balanced(0,n))+";",species);
    // The public Tree API supports this solver fixture even though its Newick
    // spelling exceeds the parser's documented nesting ceiling.
    Tree t;t.nodes.reserve(2*n-1);
    for(unsigned i=0;i<n;++i)t.nodes.push_back(Node{"g"+std::to_string(i),{},{},{}});
    NodeId root=0;
    for(NodeId i=1;i<n;++i) {
        const auto parent=t.nodes.size();t.nodes.push_back(Node{"",{},{root,i},{}});
        t.nodes[root].parent=parent;t.nodes[i].parent=parent;root=parent;
    }
    t.root=root;return t;
}
struct Fixture {
    Tree species,gene;QualityResult quality;std::map<std::string,std::string> mapping;
    Fixture(unsigned ns,unsigned ng,bool chain=false):species(fixture_tree(ns,chain,true)),gene(fixture_tree(ng,chain,false)) {
        for(unsigned i=0;i<ng;++i)mapping["g"+std::to_string(i)]="g"+std::to_string(i%ns);
        for(unsigned i=0;i<ns;++i)quality.species["g"+std::to_string(i)].detection=.8;
    }
    std::unique_ptr<UndatedDtl> model(std::string origin="uniform",bool condition=true,bool reuse=true) const {
        return std::make_unique<UndatedDtl>(species,quality,mapping,DtlParameters{.02,0.,.3},origin,condition,true,reuse);
    }
};
void consume(const ReconciliationScore& s){real(s.log_unconditional);real(s.log_ascertainment_correction);real(s.log_likelihood);mix(s.bilinear_operations);}
void inside(const Inside& a){for(auto x:a.values)real(x);for(auto x:a.counts)mix(x);real(a.log_scale);}
void emit(const ReconciliationScore& s,const UndatedDtl& model) {
    consume(s);const auto c=model.cache_statistics();const auto l=model.linear_solver_statistics();
    std::cout<<"{\"score_bits\":["<<std::bit_cast<std::uint64_t>(s.log_unconditional)<<','<<std::bit_cast<std::uint64_t>(s.log_ascertainment_correction)<<','<<std::bit_cast<std::uint64_t>(s.log_likelihood)<<"],\"bilinear\":"<<s.bilinear_operations<<",\"cache\":[";
    bool first=true;for(auto n:{c.subtree_hits,c.raw_join_hits,c.joins,c.clears,c.entries,c.bytes,c.topology_builds,c.topology_reuses,c.metadata_entries,c.directional_hits,c.directional_stores,c.directional_evictions,c.directional_peak_bytes,c.lru_evictions}) {mix(n);if(!first)std::cout<<',';std::cout<<n;first=false;}
    std::cout<<"],\"solver\":[";first=true;for(auto n:{l.iterative,l.dense,l.triangular,l.max_iterations,l.structured}) {mix(n);if(!first)std::cout<<',';std::cout<<n;first=false;}
    real(l.contraction_bound);std::cout<<','<<std::bit_cast<std::uint64_t>(l.contraction_bound)<<"]}\n";
}
void verify() {
    bool rejected=false;
    try{parse_newick(comb(1000)+";",true);}catch(const Error& e){rejected=true;std::cout<<"{\"parser_boundary\":\""<<e.what()<<"\",\"code\":"<<static_cast<int>(e.code())<<"}\n";}
    expect(rejected,"deep comb parser boundary changed");
    for(unsigned ns:{1,2,4,16,32,128,1000})for(bool chain:{false,true}) {
        const unsigned ng=ns==1000?64:std::min(128u,std::max(8u,ns*2));Fixture f(ns,ng,chain);
        for(const auto limits:{InsideCacheLimits{0,0},InsideCacheLimits{8192,3},InsideCacheLimits{}}) {
            InsideCacheBudget budget(limits);
            for(const auto* origin:{"uniform","crown"})for(bool condition:{false,true}) {
                auto model=f.model(origin,condition);
                std::cout<<"{\"species\":"<<ns<<",\"genes\":"<<ng<<",\"comb\":"<<chain<<",\"origin\":\""<<origin<<"\",\"ascertainment\":"<<condition<<",\"cache_bytes\":"<<limits.bytes<<"}\n";
                for(double eta:{0.,.37,1.,.37})emit(model->evaluate(f.gene,eta),*model);
                const auto leaf=model->leaf("g0"),joined=model->join(leaf,leaf);const auto saved_leaf=leaf,saved_joined=joined;
                for(double scale:{0.,1e-300,1.}) {
                    std::vector<double> rhs(f.species.nodes.size());for(std::size_t i=0;i<rhs.size();++i)rhs[i]=scale*(1+(i%13))*.03125;
                    const auto held=model->impl_->solve(rhs);const auto saved=held;
                    expect(held.data()!=model->impl_->solve_next.data(),"solve result points into mutable scratch");
                    for(auto x:held)real(x);
                    const auto other=model->impl_->solve(std::vector<double>(rhs.size(),scale*.25));for(auto x:other)real(x);
                    expect(held==saved,"solve result aliased mutable scratch");
                }
                inside(leaf);inside(joined);expect(leaf.values==saved_leaf.values&&joined.values==saved_joined.values,"public inside aliased scratch");
                auto edited=f.gene;for(auto& node:edited.nodes)node.length=.123;emit(model->evaluate(edited,.37),*model);
                auto generation=model->with_parameters({.03,0.,.2});model.reset();emit(generation->evaluate(f.gene,.37),*generation);
                if(ns<=4) {
                    const auto gradient=generation->evaluate_gradient(f.gene,.37);consume(gradient.score);for(auto x:gradient.gradient)real(x);
                    UndatedDtl independent(f.species,f.quality,f.mapping,{.03,0.,.2},origin,condition,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
                    const auto a=generation->evaluate(f.gene,.37),b=independent.evaluate(f.gene,.37);
                    expect(a.log_likelihood==b.log_likelihood||std::abs(a.log_likelihood-b.log_likelihood)<=1e-9,"independent dense mismatch");
                }
            }
        }
    }
    Fixture f(4,8);auto model=f.model();
    for(double eta:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
        bool caught=false;try{model->evaluate(f.gene,eta);}catch(const Error& e){caught=true;std::cout<<"{\"error\":\""<<e.what()<<"\",\"code\":"<<static_cast<int>(e.code())<<"}\n";}expect(caught,"invalid eta accepted");
    }
    emit(model->evaluate(f.gene,.37),*model);
    std::cout<<"{\"status\":\"passed\",\"checks\":"<<checks<<",\"hash\":"<<digest<<"}\n";
}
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
    auto model=f.model();std::vector<double> rhs(f.species.nodes.size(),.25),work=rhs;allocation::fail=0;allocation::tracking=true;bool caught=false;
    try{model->impl_->solve(std::move(work));}catch(const std::bad_alloc&){caught=true;}
    allocation::tracking=false;allocation::fail=-1;expect(caught,"cold solve failure missed");
    auto expected_model=f.model();expect(model->impl_->solve(rhs)==expected_model->impl_->solve(rhs),"cold solve failure recovery mismatch");
    std::cout<<"{\"direct_recovery\":true,\"checks\":"<<checks<<"}\n";
}
struct Cell {unsigned ns=32,ng=64,calls=100;bool direct=false,chain=false;};
Cell cell(const std::string& name) {
    Cell c;if(name=="solve_tiny"){c.ns=1;c.ng=8;c.calls=200000;c.direct=true;}
    else if(name=="solve_medium"){c.calls=30000;c.direct=true;}
    else if(name=="solve_large"){c.ns=1000;c.ng=64;c.calls=3000;c.direct=true;}
    else if(name=="evaluate_tiny"){c.ns=4;c.ng=8;c.calls=2000;}
    else if(name=="evaluate_medium"){}
    else if(name=="evaluate_large"){c.ns=128;c.ng=128;c.calls=10;}
    else if(name=="evaluate_comb"){c.chain=true;}
    else throw std::runtime_error("unknown cell");return c;
}
double cpu(){rusage u{};getrusage(RUSAGE_SELF,&u);return u.ru_utime.tv_sec+u.ru_utime.tv_usec/1e6+u.ru_stime.tv_sec+u.ru_stime.tv_usec/1e6;}
void timed(const std::string& name,bool allocations) {
    const auto start=std::chrono::steady_clock::now();const auto cpu_start=cpu();const auto c=cell(name);Fixture f(c.ns,c.ng,c.chain);InsideCacheBudget budget({0,0});auto model=f.model();
    std::vector<double> rhs(f.species.nodes.size()),work;for(std::size_t i=0;i<rhs.size();++i)rhs[i]=(1+(i%13))*.03125;work=rhs;
    // Warm the reusable scratch but not an inside cache (disabled throughout).
    if(c.direct)work=model->impl_->solve(std::move(work));else model->evaluate(f.gene,.37);
    const auto ready=std::chrono::steady_clock::now();const auto cpu_ready=cpu();allocation::count=0;allocation::tracking=allocations;
    for(unsigned i=0;i<c.calls;++i) {
        if(c.direct){std::copy(rhs.begin(),rhs.end(),work.begin());work=model->impl_->solve(std::move(work));real(work[i%work.size()]);}
        else consume(model->evaluate(f.gene,.37));
    }
    allocation::tracking=false;const auto end=std::chrono::steady_clock::now();const auto cpu_end=cpu();rusage usage{};getrusage(RUSAGE_SELF,&usage);
    const auto l=model->linear_solver_statistics();
    std::cout<<std::setprecision(17)<<"{\"cell\":\""<<name<<"\",\"calls\":"<<c.calls<<",\"setup_seconds\":"<<std::chrono::duration<double>(ready-start).count()<<",\"kernel_seconds\":"<<std::chrono::duration<double>(end-ready).count()<<",\"setup_cpu_seconds\":"<<cpu_ready-cpu_start<<",\"kernel_cpu_seconds\":"<<cpu_end-cpu_ready<<",\"cpu_seconds\":"<<cpu_end-cpu_start<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"allocations\":"<<allocation::count<<",\"triangular\":"<<l.triangular<<",\"working_memory_bytes\":"<<model->working_memory_bytes()<<",\"hash\":"<<digest<<"}\n";
}
}
int main(int argc,char** argv){try{
    if(argc==2&&std::string(argv[1])=="verify")p07::verify();
    else if(argc==2&&std::string(argv[1])=="failure")p07::failure_audit();
    else if(argc==3&&(std::string(argv[1])=="time"||std::string(argv[1])=="allocations"))p07::timed(argv[2],std::string(argv[1])=="allocations");
    else return 2;return 0;
}catch(const std::exception& e){allocation::tracking=false;std::cerr<<e.what()<<'\n';return 1;}}
