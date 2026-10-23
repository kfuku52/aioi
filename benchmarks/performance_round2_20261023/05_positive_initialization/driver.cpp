#include "aioi/detail/positive_recipients.hpp"
#include "aioi/error.hpp"
#ifdef VERIFY_BASELINE
#include "frozen_baseline.hpp"
#endif
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <ctime>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>

namespace allocation {
std::uint64_t calls=0, bytes=0;
long fail_after=-1;
bool failed=false;
void* alloc(std::size_t size) {
    if(fail_after==0) {fail_after=-1;failed=true;throw std::bad_alloc();}
    if(fail_after>0) --fail_after;
    if(void* result=std::malloc(size?size:1)) {++calls;bytes+=size;return result;}
    throw std::bad_alloc();
}
}
void* operator new(std::size_t size) {return allocation::alloc(size);}
void* operator new[](std::size_t size) {return allocation::alloc(size);}
void operator delete(void* ptr) noexcept {std::free(ptr);}
void operator delete[](void* ptr) noexcept {std::free(ptr);}
void operator delete(void* ptr,std::size_t) noexcept {std::free(ptr);}
void operator delete[](void* ptr,std::size_t) noexcept {std::free(ptr);}
namespace {
using Clock=std::chrono::steady_clock;
std::uint64_t checks=0, digest=1469598103934665603ULL;
void hash(std::uint64_t v) {digest^=v;digest*=1099511628211ULL;}
void expect(bool pass,const char* what) {++checks;if(!pass) throw std::runtime_error(what);}
void identical(const std::vector<double>& a,const std::vector<double>& b) {
    expect(a.size()==b.size(),"Output sizes differ");
    for(std::size_t i=0;i<a.size();++i) {const auto bits=std::bit_cast<std::uint64_t>(a[i]);expect(bits==std::bit_cast<std::uint64_t>(b[i]),"Output bits differ");hash(bits);}
}
aioi::Tree tree(unsigned tips,bool comb) {
    aioi::Tree t;
    std::function<aioi::NodeId(unsigned)> build=[&](unsigned count) {
        const auto id=t.nodes.size();t.nodes.emplace_back();
        if(count>1) {
            const auto left=build(comb?1:count/2),right=build(comb?count-1:count-count/2);
            t.nodes[id].children={left,right};t.nodes[left].parent=id;t.nodes[right].parent=id;
        }
        return id;
    };
    t.root=build(tips);
    std::vector<aioi::NodeId> permutation(t.nodes.size());std::iota(permutation.begin(),permutation.end(),0);
    std::mt19937 generator(2026102305U+tips+unsigned(comb));std::shuffle(permutation.begin(),permutation.end(),generator);
    aioi::Tree shuffled;shuffled.nodes.resize(t.nodes.size());shuffled.root=permutation[t.root];
    for(std::size_t i=0;i<t.nodes.size();++i) {
        auto& node=shuffled.nodes[permutation[i]];
        if(t.nodes[i].parent) node.parent=permutation[*t.nodes[i].parent];
        for(auto child:t.nodes[i].children) node.children.push_back(permutation[child]);
    }
    return shuffled;
}
std::vector<double> values(std::size_t count,unsigned kind) {
    std::vector<double> v(count);std::mt19937 gen(2026102305U+unsigned(count));
    for(std::size_t i=0;i<count;++i) {
        switch(kind) {
        case 0:v[i]=0.;break;
        case 1:v[i]=-0.;break;
        case 2:v[i]=1e-300;break;
        case 3:v[i]=i%7?1e-290:1e250;break;
        default:v[i]=std::ldexp(double((gen()%1024)+1),-int(gen()%1000));break;
        }
    }
    return v;
}
#ifdef VERIFY_BASELINE
bool ancestor(const aioi::Tree& t,std::size_t a,std::size_t b) {
    for(;;) {if(a==b) return true;if(!t.nodes[b].parent) return false;b=*t.nodes[b].parent;}
}
void dense(const aioi::Tree& t,bool descendants,const std::vector<double>& v,const std::vector<double>& out,const std::vector<std::size_t>& counts) {
    for(std::size_t i=0;i<v.size();++i) {
        std::size_t count=0;long double sum=0,comp=0;
        for(std::size_t j=0;j<v.size();++j) {
            if((!ancestor(t,i,j)&&!ancestor(t,j,i))||(descendants&&i!=j&&ancestor(t,i,j))) {
                ++count;const long double value=v[j],next=sum+value;
                comp+=std::abs(sum)>=std::abs(value)?(sum-next)+value:(value-next)+sum;sum=next;
            }
        }
        expect(count==counts[i],"Independent membership count differs");
        const double expected=count?static_cast<double>((sum+comp)/static_cast<long double>(count)):0.;
        expect(expected==out[i]||std::abs(expected-out[i])<=3e-14*std::abs(expected),"Independent dense positive sum differs");
    }
}
template<class Plan> std::pair<int,std::string> wrong_size(Plan& p,std::size_t n) {
    std::vector<double> wrong(n+1),out{17.,19.};
    try {p.means(wrong,out);} catch(const aioi::Error& e) {expect(out==std::vector<double>({17.,19.}),"Invalid input mutated output");return {int(e.code()),e.what()};}
    throw std::runtime_error("Incorrect input length accepted");
}
void verify() {
    for(unsigned tips=1;tips<=1000;++tips) for(bool comb:{false,true}) for(bool descendants:{false,true}) {
        auto t=tree(tips,comb);aioi::detail::BaselinePositiveRecipients baseline(t,descendants);aioi::detail::PositiveRecipients candidate(t,descendants);
        expect(baseline.counts()==candidate.counts(),"Counts differ");hash(t.root);
        for(unsigned kind=0;kind<5;++kind) {
            auto input=values(t.nodes.size(),kind);std::vector<double> a(t.nodes.size()+7,8.),b(t.nodes.size()+7,8.);
            baseline.means(input,a);candidate.means(input,b);identical(a,b);
            if(tips==1||tips==2||tips==3||tips==8||tips==50) dense(t,descendants,input,b,candidate.counts());
            auto alias_a=input,alias_b=input;baseline.means(alias_a,alias_a);candidate.means(alias_b,alias_b);identical(a,alias_b);identical(alias_a,alias_b);
            auto zero=values(input.size(),0);baseline.means(zero,a);candidate.means(zero,b);baseline.means(input,a);candidate.means(input,b);identical(a,b);
        }
        expect(wrong_size(baseline,t.nodes.size())==wrong_size(candidate,t.nodes.size()),"Exception code/message differ");
        auto input=values(t.nodes.size(),4);std::vector<double> a,b;baseline.means(input,a);candidate.means(input,b);identical(a,b);
        if(tips==1||tips==2||tips==8||tips==1000) for(long fail=0;fail<3;++fail) {
            auto recover=[&](auto& recovering) {
                std::vector<double> out;allocation::failed=false;allocation::fail_after=fail;
                try {recovering.means(input,out);} catch(const std::bad_alloc&) {}
                allocation::fail_after=-1;expect(allocation::failed,"Allocation injection did not fire");
                recovering.means(input,out);identical(a,out);
            };
            aioi::detail::BaselinePositiveRecipients recovering_baseline(t,descendants);recover(recovering_baseline);
            aioi::detail::PositiveRecipients recovering_candidate(t,descendants);recover(recovering_candidate);
        }
    }
    aioi::Tree nonbinary;nonbinary.nodes.resize(4);nonbinary.nodes[0].children={1,2,3};
    auto error=[](auto factory) {try {factory();}catch(const aioi::Error& e) {return std::pair<int,std::string>{int(e.code()),e.what()};}throw std::runtime_error("Nonbinary tree accepted");};
    expect(error([&]{aioi::detail::BaselinePositiveRecipients p(nonbinary);})==error([&]{aioi::detail::PositiveRecipients p(nonbinary);}),"Constructor errors differ");
    std::cout<<"{\"mode\":\"verify\",\"checks\":"<<checks<<",\"digest\":\""<<std::hex<<digest<<"\",\"cases\":4000,\"status\":\"passed\"}\n";
}
#endif
void bench(bool comb,unsigned tips,bool descendants,std::uint64_t loops) {
    auto t=tree(tips,comb);auto input=values(t.nodes.size(),4);std::vector<double> output;
    const auto c0=Clock::now();const auto ca=allocation::calls;const auto cb=allocation::bytes;
    aioi::detail::PositiveRecipients plan(t,descendants);
    const auto c1=Clock::now();const auto construction_allocations=allocation::calls-ca,construction_bytes=allocation::bytes-cb;
    const auto fa=allocation::calls,fb=allocation::bytes;const auto f0=Clock::now();plan.means(input,output);const auto f1=Clock::now();
    const auto first_allocations=allocation::calls-fa,first_bytes=allocation::bytes-fb;
    const auto wa=allocation::calls,wb=allocation::bytes;const auto cpu0=std::clock();const auto start=Clock::now();
    for(std::uint64_t i=0;i<loops;++i) plan.means(input,output);
    const auto stop=Clock::now();const auto cpu1=std::clock();const auto warm_allocations=allocation::calls-wa,warm_bytes=allocation::bytes-wb;
    for(double v:output) hash(std::bit_cast<std::uint64_t>(v));for(auto count:plan.counts()) hash(count);
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    const double total_cpu=usage.ru_utime.tv_sec+usage.ru_utime.tv_usec*1e-6+usage.ru_stime.tv_sec+usage.ru_stime.tv_usec*1e-6;
    std::cout<<std::setprecision(17)<<"{\"mode\":\"bench\",\"tips\":"<<tips<<",\"shape\":\""<<(comb?"comb":"balanced")<<"\",\"descendants\":"<<(descendants?"true":"false")<<",\"loops\":"<<loops
    <<",\"kernel_wall_s\":"<<std::chrono::duration<double>(stop-start).count()<<",\"kernel_cpu_s\":"<<double(cpu1-cpu0)/CLOCKS_PER_SEC<<",\"process_cpu_s\":"<<total_cpu<<",\"maxrss_raw\":"<<usage.ru_maxrss
    <<",\"construct_wall_s\":"<<std::chrono::duration<double>(c1-c0).count()<<",\"construct_allocations\":"<<construction_allocations<<",\"construct_bytes\":"<<construction_bytes
    <<",\"first_wall_s\":"<<std::chrono::duration<double>(f1-f0).count()<<",\"first_allocations\":"<<first_allocations<<",\"first_bytes\":"<<first_bytes
    <<",\"warm_allocations\":"<<warm_allocations<<",\"warm_bytes\":"<<warm_bytes<<",\"working_memory_bytes\":"<<plan.working_memory_bytes()<<",\"digest\":\""<<std::hex<<digest<<"\"}\n";
}
}
int main(int argc,char** argv) {
    try {
#ifdef VERIFY_BASELINE
        if(argc==2&&std::string(argv[1])=="--verify") {verify();return 0;}
#endif
        if(argc!=6||std::string(argv[1])!="--bench") throw std::runtime_error("Expected --bench SHAPE TIPS DESCENDANTS LOOPS");
        bench(std::string(argv[2])=="comb",std::stoul(argv[3]),std::stoul(argv[4])!=0,std::stoull(argv[5]));
    }catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
