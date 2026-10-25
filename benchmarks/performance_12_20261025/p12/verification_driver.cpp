#include "aioi/optimize.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>

namespace allocation {
thread_local bool active=false;
thread_local std::uint64_t count=0;
thread_local std::int64_t fail_after=-1;
void event() {if(active) {++count;if(fail_after==0) throw std::bad_alloc();if(fail_after>0) --fail_after;}}
}
#if defined(VERIFY_BASELINE) || defined(ALLOCATION_PROBE)
void* operator new(std::size_t n) {allocation::event();if(void* p=std::malloc(n?n:1)) return p;throw std::bad_alloc();}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
#endif

namespace aioi_p09_baseline {
aioi::VectorMaximum maximize_quasi_newton(std::vector<double>,double,const std::vector<double>&,const std::vector<double>&,
    const std::function<bool(const std::vector<double>&,double&)>&,std::size_t,
    const std::function<bool(const std::vector<double>&,double&,std::vector<double>&)>&);
}
using Point=std::vector<double>;
using Evaluate=std::function<bool(const Point&,double&)>;
using Gradient=std::function<bool(const Point&,double&,Point&)>;
using Optimizer=aioi::VectorMaximum(*)(Point,double,const Point&,const Point&,const Evaluate&,std::size_t,const Gradient&);
using Trace=std::vector<std::uint64_t>;
struct Case {std::string kind;std::size_t n=4,budget=100000,throw_at=100000,iterations=60;bool analytic=false,shared_bounds=false,nested=false;int analytic_fault=0;};
struct Observation {aioi::VectorMaximum result{{},0,true};std::size_t calls=0,analytic_calls=0;std::string exception;};
static std::uint64_t bits(double x) {return std::bit_cast<std::uint64_t>(x);}
static double objective(const Point& x,const std::string& kind) {
    double v=0;
    if(kind=="curved") {for(std::size_t i=0;i+1<x.size();++i) {const double d=x[i+1]-x[i]*x[i];const double e=1-x[i];v-=100*d*d+e*e;}}
    else {for(std::size_t i=0;i<x.size();++i) {const double target=kind=="boundary"?(i%2?2.:-2.):(.1*static_cast<double>(i%5)-.2);const double d=x[i]-target;v-=(1.+.1*static_cast<double>(i))*d*d;}}
    return v;
}
static void point_event(Trace* trace,std::uint64_t tag,const Point& x) {
    if(!trace) return;trace->push_back(tag);trace->push_back(x.size());for(double v:x) trace->push_back(bits(v));
}
static Observation run_case(Optimizer optimize,const Case& spec,Trace* trace=nullptr) {
    Point initial(spec.n),lower(spec.n,-1),upper(spec.n,1);
    for(std::size_t i=0;i<spec.n;++i) initial[i]=spec.kind=="curved"?(i%2?.8:-.6):(.7-.1*static_cast<double>(i%4));
    if(spec.kind=="fixed"&&!lower.empty()) upper[0]=lower[0]=initial[0];
    if(spec.kind=="boundary") for(std::size_t i=0;i<spec.n;++i) initial[i]=i%2?1:-1;
    if(spec.shared_bounds) initial=lower;
    const double initial_value=objective(initial,spec.kind);
    Observation out;
    Evaluate evaluate=[&](const Point& x,double& f) {
        point_event(trace,1,x);const auto index=out.calls++;
        if(spec.nested&&index==0) {
            if(trace) trace->push_back(11);
            Case inner{"quadratic",3};inner.iterations=4;
            auto observed=run_case(optimize,inner,trace);
            if(trace) {trace->push_back(12);trace->push_back(bits(observed.result.value));}
        }
        if(index==spec.throw_at) {if(trace) trace->push_back(99);throw std::runtime_error("registered callback exception");}
        const bool ok=index<spec.budget;
        if(ok) {
            f=objective(x,spec.kind);
            if(spec.kind=="nan"&&index==2) f=std::numeric_limits<double>::quiet_NaN();
            if(spec.kind=="inf"&&index==3) f=-std::numeric_limits<double>::infinity();
        }
        if(trace) {trace->push_back(ok?1:0);trace->push_back(bits(f));}
        return ok;
    };
    Gradient analytic;
    if(spec.analytic) analytic=[&](const Point& x,double& f,Point& g) {
        point_event(trace,2,x);const auto index=out.analytic_calls++;
        if(index==spec.throw_at) throw std::runtime_error("registered analytic exception");
        if(index>=spec.budget) {if(trace) trace->push_back(0);return false;}
        f=objective(x,"quadratic");g.resize(x.size());
        for(std::size_t i=0;i<x.size();++i) g[i]=-2*(1.+.1*static_cast<double>(i))*(x[i]-(.1*static_cast<double>(i%5)-.2));
        if(spec.analytic_fault==1) g.resize(g.size()+1);
        if(spec.analytic_fault==2) f=std::numeric_limits<double>::quiet_NaN();
        if(spec.analytic_fault==3&&!g.empty()) g[0]=std::numeric_limits<double>::infinity();
        if(trace) {trace->push_back(1);trace->push_back(bits(f));point_event(trace,3,g);}
        return true;
    };
    try {out.result=optimize(initial,initial_value,lower,spec.shared_bounds?lower:upper,evaluate,spec.iterations,analytic);}
    catch(const std::bad_alloc&) {throw;}
    catch(const std::exception& e) {out.exception=std::string(typeid(e).name())+":"+e.what();}
    if(trace) {point_event(trace,4,out.result.x);trace->push_back(bits(out.result.value));trace->push_back(out.result.complete);trace->push_back(out.calls);trace->push_back(out.analytic_calls);for(unsigned char c:out.exception) trace->push_back(c);}
    return out;
}
static std::uint64_t digest=1469598103934665603ULL;
static void fold(std::uint64_t v) {digest^=v;digest*=1099511628211ULL;}
static void fold(const Observation& o) {for(double x:o.result.x) fold(bits(x));fold(bits(o.result.value));fold(o.result.complete);fold(o.calls);fold(o.analytic_calls);for(unsigned char c:o.exception) fold(c);}
static void require(bool v,const char* text) {if(!v) throw std::runtime_error(text);}
#ifdef VERIFY_BASELINE
static void verify() {
    std::size_t cases=0;
    for(const auto& kind:{"quadratic","curved","boundary","fixed","nan","inf"})
    for(std::size_t n:{0,1,2,4,12})
    for(std::size_t budget:{0,1,2,3,7,25,100000})
    for(std::size_t iterations:{0,1,60}) {
        Case c{kind,n,budget};c.iterations=iterations;
        Trace a,b;auto x=run_case(aioi_p09_baseline::maximize_quasi_newton,c,&a);auto y=run_case(aioi::maximize_quasi_newton,c,&b);
        require(a==b,"finite-difference optimizer trace mismatch");fold(x);fold(y);++cases;
    }
    for(std::size_t n:{0,1,4,12}) for(std::size_t throw_at:{0,1,2,7,31}) {
        Case c{"quadratic",n};c.throw_at=throw_at;
        for(bool analytic:{false,true}) {c.analytic=analytic;Trace a,b;run_case(aioi_p09_baseline::maximize_quasi_newton,c,&a);run_case(aioi::maximize_quasi_newton,c,&b);require(a==b,"callback exception trace mismatch");++cases;}
    }
    for(std::size_t n:{1,4,12}) for(int fault:{0,1,2,3}) for(std::size_t budget:{0,1,3,100000}) {
        Case c{"quadratic",n,budget};c.analytic=true;c.analytic_fault=fault;
        Trace a,b;run_case(aioi_p09_baseline::maximize_quasi_newton,c,&a);run_case(aioi::maximize_quasi_newton,c,&b);require(a==b,"analytic control trace mismatch");++cases;
    }
    for(bool nested:{false,true}) {Case c{"quadratic",4};c.nested=nested;c.shared_bounds=!nested;Trace a,b;run_case(aioi_p09_baseline::maximize_quasi_newton,c,&a);run_case(aioi::maximize_quasi_newton,c,&b);require(a==b,"nested/aliased-bound trace mismatch");++cases;}
    // Count an entire zero-iteration initial gradient, independently of formula
    // shape, then inject bad_alloc at every actual optimizer allocation.
    std::size_t injection_cases=0;
    for(auto optimize:{aioi_p09_baseline::maximize_quasi_newton,aioi::maximize_quasi_newton})
    for(bool analytic:{false,true}) for(std::size_t iterations:{0,3}) {
        Case c{"quadratic",4};c.iterations=iterations;c.analytic=analytic;
        allocation::count=0;allocation::active=true;auto expected=run_case(optimize,c);allocation::active=false;
        const auto total=allocation::count;
        for(std::uint64_t ordinal=0;ordinal<total;++ordinal) {
            allocation::fail_after=static_cast<std::int64_t>(ordinal);allocation::active=true;bool caught=false;
            try {(void)run_case(optimize,c);} catch(const std::bad_alloc&) {caught=true;}
            allocation::active=false;allocation::fail_after=-1;require(caught,"injected allocation failure swallowed");
            auto retried=run_case(optimize,c);require(bits(expected.result.value)==bits(retried.result.value)&&expected.result.x==retried.result.x&&expected.calls==retried.calls,"allocation failure polluted independent retry");++injection_cases;
        }
    }
    std::cout<<"{\"status\":\"pass\",\"exact_trace_cases\":"<<cases<<",\"allocation_failure_cases\":"<<injection_cases<<",\"digest\":\""<<std::hex<<digest<<"\"}\n";
}
#endif
int main(int argc,char** argv) {try {
#ifdef VERIFY_BASELINE
    if(argc==1||std::string(argv[1])=="verify") {verify();return 0;}
#endif
    require(argc==6,"usage: driver function dimensions repeats iterations name");
    Case c{argv[1],std::stoull(argv[2])};c.analytic=c.kind=="analytic";c.iterations=std::stoull(argv[4]);const auto repeats=std::stoull(argv[3]);
    std::uint64_t calls=0,analytic_calls=0;allocation::count=0;
#ifdef ALLOCATION_PROBE
    allocation::active=true;
#else
    allocation::active=false;
#endif
    const auto start=std::chrono::steady_clock::now();
    for(std::size_t r=0;r<repeats;++r) {auto o=run_case(aioi::maximize_quasi_newton,c);fold(o);calls+=o.calls;analytic_calls+=o.analytic_calls;}
    const double wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();allocation::active=false;
    struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
    const double cpu=static_cast<double>(usage.ru_utime.tv_sec+usage.ru_stime.tv_sec)+1e-6*static_cast<double>(usage.ru_utime.tv_usec+usage.ru_stime.tv_usec);
    std::cout.precision(17);std::cout<<"{\"name\":\""<<argv[5]<<"\",\"digest\":\""<<std::hex<<digest<<std::dec<<"\",\"optimizer_calls\":"<<repeats<<",\"evaluation_calls\":"<<calls<<",\"analytic_calls\":"<<analytic_calls<<",\"cpp_allocations\":"<<allocation::count<<",\"optimizer_wall_seconds\":"<<wall<<",\"cpu_seconds\":"<<cpu<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<"}\n";
}catch(const std::exception& e) {allocation::active=false;allocation::fail_after=-1;std::cerr<<e.what()<<'\n';return 1;}}
