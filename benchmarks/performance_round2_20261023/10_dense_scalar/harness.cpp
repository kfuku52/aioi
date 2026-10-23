#include "aioi/detail/dense_lu.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <atomic>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <random>
#include <string>
#include <sys/resource.h>
#include <time.h>
#include <vector>

#ifdef AIOI_ALLOC_PROBE
static std::atomic<std::size_t> allocations{0};
static long failure=-1;
void* operator new(std::size_t n) {if(failure==0) throw std::bad_alloc();if(failure>0) --failure;allocations.fetch_add(1,std::memory_order_relaxed);if(void* p=std::malloc(n?n:1)) return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete[](void* p) noexcept {::operator delete(p);}
void operator delete[](void* p,std::size_t) noexcept {::operator delete(p);}
#endif
using Clock=std::chrono::steady_clock;
static std::uint64_t digest=14695981039346656037ULL;
void mix(double x) {digest^=std::bit_cast<std::uint64_t>(x);digest*=1099511628211ULL;}
std::vector<double> matrix(unsigned n,unsigned kind,std::mt19937_64& rng) {
    std::vector<double> a(n*n);
    for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) {
        if(kind==2) a[i*n+j]=1./double(i+j+1);
        else if(kind==3) a[i*n+j]=(i==j?1.:0.)+(i+1==j?.999999999999:0.);
        else a[i*n+j]=i==j?.8:-double(rng()%1000)/(1000.*double(n)*8.);
    }
    if(kind==1&&n>1) for(unsigned i=n;i>1;--i) {const auto p=unsigned(rng()%i);for(unsigned j=0;j<n;++j) std::swap(a[(i-1)*n+j],a[p*n+j]);}
    return a;
}
void bits(const std::vector<double>& x) {for(double v:x) std::cout<<' '<<std::hex<<std::bit_cast<std::uint64_t>(v)<<std::dec;}
void independent(const std::vector<double>& a,const std::vector<double>& b,const std::vector<double>& x,bool conditioned) {
    const auto n=b.size();long double norm=0,residual=0;
    for(unsigned i=0;i<n;++i) {
        long double v=0;for(unsigned j=0;j<n;++j) v+=static_cast<long double>(a[i*n+j])*static_cast<long double>(x[j]);
        residual=std::max(residual,std::abs(v-static_cast<long double>(b[i])));norm=std::max(norm,std::abs(static_cast<long double>(b[i])));
    }
    if(!(residual<=2e-10L*std::max(norm,1e-100L))) throw std::runtime_error("independent residual failed");
    if(conditioned&&n<=31) {
        std::vector<long double> m(a.begin(),a.end()),v(b.begin(),b.end());
        for(unsigned k=0;k<n;++k) {
            unsigned p=k;for(unsigned i=k+1;i<n;++i) if(std::abs(m[i*n+k])>std::abs(m[p*n+k])) p=i;
            if(p!=k) {for(unsigned j=0;j<n;++j) std::swap(m[k*n+j],m[p*n+j]);std::swap(v[k],v[p]);}
            for(unsigned i=k+1;i<n;++i) {long double f=m[i*n+k]/m[k*n+k];for(unsigned j=k+1;j<n;++j) m[i*n+j]-=f*m[k*n+j];v[i]-=f*v[k];}
        }
        for(unsigned i=n;i-->0;) {for(unsigned j=i+1;j<n;++j) v[i]-=m[i*n+j]*v[j];v[i]/=m[i*n+i];}
        for(unsigned i=0;i<n;++i) if(!(std::abs(v[i]-static_cast<long double>(x[i]))<=2e-11L*std::max(norm,1e-100L))) throw std::runtime_error("independent solution failed");
    }
}
void audit() {
    std::mt19937_64 rng(2026102310);unsigned cases=0,rejected=0,accepted=0;
    std::cout<<"long_double_digits "<<std::numeric_limits<long double>::digits<<'\n';
    const std::vector<unsigned> sizes={1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,65,127,129,255,257,511};
    for(bool reference:{false,true}) for(unsigned n:sizes) for(unsigned kind:{0u,1u,2u,3u}) {
        if(kind==2&&n>33) continue;
        auto a=matrix(n,kind,rng);
        for(unsigned r=0;r<6;++r) {
            std::vector<double> b(n);const double scale=r==0?0:r==1?1e-280:r==2?1e200:r==3?1:r==4?1e-95:1e-105;
            for(auto& v:b) v=scale*double(int(rng()%101)-50)/51.;
            std::cout<<"solve "<<cases++<<' '<<reference<<' '<<n<<' '<<kind<<' '<<r;
            try {
                aioi::detail::DenseLu lu(a,reference);auto x=lu.solve(b);const auto again=lu.solve(b);
                for(unsigned i=0;i<n;++i) if(std::bit_cast<std::uint64_t>(x[i])!=std::bit_cast<std::uint64_t>(again[i])) throw std::runtime_error("repeat not bit identical");
                independent(a,b,x,kind<2);std::cout<<" OK";bits(x);++accepted;
            } catch(const aioi::Error& e) {std::cout<<" ERROR "<<int(e.code())<<' '<<e.what();++rejected;}
            std::cout<<'\n';
        }
    }
    // Explicit threshold and invalid shape cases, including output after recovery.
    for(bool reference:{false,true}) for(const auto& a:std::vector<std::vector<double>>{{},{1,2,3},{1,1,1,1},{1e-14},{std::nextafter(1e-14,0.)},{1,0,0,1e-14},{1,0,0,1e-15}}) {
        std::cout<<"boundary "<<cases++<<' '<<reference;
        try {aioi::detail::DenseLu lu(a,reference);const auto n=static_cast<std::size_t>(std::sqrt(a.size()));auto x=lu.solve(std::vector<double>(n,1));std::cout<<" OK";bits(x);} catch(const aioi::Error& e) {std::cout<<" ERROR "<<int(e.code())<<' '<<e.what();}
        std::cout<<'\n';
    }
    for(bool reference:{false,true}) {
        auto a=matrix(7,0,rng);aioi::detail::DenseLu lu(a,reference);
        for(unsigned n:{0u,6u,8u}) {std::cout<<"rhs_shape "<<reference<<' '<<n;try {lu.solve(std::vector<double>(n));throw std::runtime_error("bad shape accepted");}catch(const aioi::Error& e) {std::cout<<' '<<int(e.code())<<' '<<e.what()<<'\n';}}
#ifdef AIOI_ALLOC_PROBE
        for(long fail:{0L,1L}) {std::vector<double> b(7,1);std::cout<<"allocation_failure "<<reference<<' '<<fail;failure=fail;try {lu.solve(b);failure=-1;throw std::runtime_error("missing allocation failure");}catch(const std::bad_alloc&) {failure=-1;std::cout<<" bad_alloc recovered";bits(lu.solve(b));std::cout<<'\n';}}
#endif
    }
    for(bool reference:{false,true}) for(unsigned n:{1u,3u,7u,31u,127u}) {
        auto a=matrix(n,0,rng);aioi::detail::DenseLu lu(a,reference);
        for(double margin:{1e-12,.01,.5,.99,0.,1.,-1.,std::numeric_limits<double>::quiet_NaN()}) {
            std::cout<<"witness "<<reference<<' '<<n<<' '<<std::bit_cast<std::uint64_t>(margin);
            try {auto x=lu.positive_witness(margin);std::cout<<" OK";bits(x);}catch(const aioi::Error& e) {std::cout<<" ERROR "<<int(e.code())<<' '<<e.what();}std::cout<<'\n';
        }
    }
    std::cout<<"audit_totals "<<cases<<' '<<accepted<<' '<<rejected<<'\n';
    if(!accepted||!rejected) throw std::runtime_error("audit missing acceptance/rejection coverage");
}
void decimal_cases() {
    std::mt19937_64 rng(2026102310);
    for(unsigned n:{1u,3u,7u,15u}) for(unsigned kind:{0u,1u}) {
        auto a=matrix(n,kind,rng);std::vector<double> b(n);for(auto& v:b) v=double(int(rng()%101)-50)/51.;
        aioi::detail::DenseLu lu(a,false);auto x=lu.solve(b);
        std::cout<<"{\"n\":"<<n<<",\"a\":["<<std::setprecision(17);for(unsigned i=0;i<a.size();++i) std::cout<<(i?",":"")<<a[i];
        std::cout<<"],\"b\":[";for(unsigned i=0;i<n;++i) std::cout<<(i?",":"")<<b[i];std::cout<<"],\"x\":[";for(unsigned i=0;i<n;++i) std::cout<<(i?",":"")<<x[i];std::cout<<"]}\n";
    }
}
double cpu_seconds() {timespec t{};clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return double(t.tv_sec)+double(t.tv_nsec)*1e-9;}
void bench() {
    std::mt19937_64 rng(2026102310);
    for(bool reference:{false,true}) for(unsigned n:{1u,7u,15u,31u,63u,127u,255u,511u}) {
        auto start=Clock::now();auto a=matrix(n,0,rng);aioi::detail::DenseLu lu(a,reference);
        std::vector<std::vector<double>> rhs(4,std::vector<double>(n));
        for(unsigned r=0;r<rhs.size();++r) for(double& v:rhs[r]) v=(r==0?0.:r==1?1e-280:r==2?1.:1e150)*double(int(rng()%101)-50)/51.;
        const double setup=std::chrono::duration<double>(Clock::now()-start).count();
        const unsigned repeats=std::max(512u,20000000u/(n*n+20));
        auto warm=lu.solve(rhs[2]);for(double v:warm) mix(v);
        const double cpu0=cpu_seconds();start=Clock::now();
        for(unsigned r=0;r<repeats;++r) {auto x=lu.solve(rhs[r%4]);for(double v:x) mix(v);}
        const double wall=std::chrono::duration<double>(Clock::now()-start).count(),cpu=cpu_seconds()-cpu0;
        struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
        std::cout<<"{\"reference\":"<<reference<<",\"n\":"<<n<<",\"repeats\":"<<repeats<<",\"setup_wall_s\":"<<std::setprecision(12)<<setup<<",\"wall_s\":"<<wall<<",\"cpu_s\":"<<cpu<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"allocations\":null"<<",\"digest\":\""<<std::hex<<digest<<std::dec<<"\"}\n";
    }
}
void residual_boundary() {
    std::mt19937_64 rng(2026102310);
    for(bool reference:{false,true}) for(unsigned n:{8u,9u,10u,11u}) {
        auto a=matrix(n,2,rng);aioi::detail::DenseLu lu(a,reference);
        for(int exponent=9;exponent<=31;++exponent) for(unsigned trial=0;trial<64;++trial) {
            std::vector<double> b(n);for(auto& v:b) v=1+std::ldexp(double(int(rng()%101)-50)/51.,-exponent);
            std::cout<<"residual_boundary "<<reference<<' '<<n<<' '<<exponent<<' '<<trial;
            try {auto x=lu.solve(b);std::cout<<" OK";bits(x);}catch(const aioi::Error& e) {std::cout<<" ERROR "<<int(e.code())<<' '<<e.what();}std::cout<<'\n';
        }
    }
}
void allocation_probe() {
#ifdef AIOI_ALLOC_PROBE
    std::mt19937_64 rng(2026102310);
    for(bool reference:{false,true}) for(unsigned n:{1u,7u,15u,31u,63u,127u,255u,511u}) {
        auto a=matrix(n,0,rng);aioi::detail::DenseLu lu(a,reference);
        std::vector<std::vector<double>> rhs(4,std::vector<double>(n));
        for(unsigned r=0;r<rhs.size();++r) for(double& v:rhs[r]) v=(r==0?0.:r==1?1e-280:r==2?1.:1e150)*double(int(rng()%101)-50)/51.;
        constexpr unsigned count=16;const auto before=allocations.load();
        for(unsigned r=0;r<count;++r) {auto x=lu.solve(rhs[r%4]);for(double v:x) mix(v);}
        const auto allocs=allocations.load()-before;
        std::cout<<"{\"reference\":"<<reference<<",\"n\":"<<n<<",\"calls\":"<<count<<",\"allocations\":"<<allocs<<",\"digest\":\""<<std::hex<<digest<<std::dec<<"\"}\n";
    }
#else
    throw std::runtime_error("allocation probe requires separate instrumented binary");
#endif
}
int main(int argc,char** argv) {try {const std::string mode=argc>1?argv[1]:"audit";if(mode=="audit") audit();else if(mode=="decimal") decimal_cases();else if(mode=="bench") bench();else if(mode=="alloc") allocation_probe();else if(mode=="boundary") residual_boundary();else throw std::runtime_error("unknown mode");}catch(const std::exception& e) {
#ifdef AIOI_ALLOC_PROBE
failure=-1;
#endif
std::cerr<<e.what()<<'\n';return 1;}}
