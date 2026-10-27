// Exercise interrupted LRU insertions and recovery on the same model object.
#include "aioi/reconciliation.hpp"
#include <bit>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
namespace allocation {bool tracking=false;long count=0,fail=-1;}
void* operator new(std::size_t n) {
    if(allocation::tracking) {++allocation::count;if(allocation::fail==0) throw std::bad_alloc();if(allocation::fail>0)--allocation::fail;}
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
int main() {try {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,32)+";",true),gene=parse_newick(balanced(0,64)+";",false);
    QualityResult quality;std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<32;++i)quality.species["g"+std::to_string(i)].detection=.8;
    for(unsigned i=0;i<64;++i)mapping["g"+std::to_string(i)]="g"+std::to_string(i%32);
    auto make=[&]() {auto m=std::make_unique<UndatedDtl>(species,quality,mapping,DtlParameters{.02,.01,.3});m->evaluate(gene,.3);return m;};
    auto expected_model=make();const auto expected=expected_model->evaluate(gene,.6);
    auto counted=make();allocation::tracking=true;counted->evaluate(gene,.6);allocation::tracking=false;
    const auto count=allocation::count;unsigned recovered=0;
    for(long point=0;point<count;++point) {
        auto model=make();allocation::fail=point;allocation::tracking=true;bool caught=false;
        try {model->evaluate(gene,.6);}catch(const std::bad_alloc&) {caught=true;}
        allocation::tracking=false;allocation::fail=-1;
        if(!caught)throw std::runtime_error("Fault point missed");
        const auto result=model->evaluate(gene,.6);
        if(std::bit_cast<std::uint64_t>(result.log_likelihood)!=std::bit_cast<std::uint64_t>(expected.log_likelihood))
            throw std::runtime_error("Interrupted insertion changed recovered likelihood");
        {InsideCacheBudget small({8192,3});model->evaluate(gene,.37);}
        {InsideCacheBudget zero({0,0});model->evaluate(gene,.3);}
        model->evaluate(gene,.6);++recovered;
    }
    std::cout<<"{\"allocations\":"<<count<<",\"recoveries\":"<<recovered<<"}\n";
}catch(const std::exception& error) {allocation::tracking=false;std::cerr<<error.what()<<'\n';return 1;}}
