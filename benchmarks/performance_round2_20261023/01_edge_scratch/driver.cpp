#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <random>
#include <stdexcept>
#include <sys/resource.h>

namespace allocation { bool armed=false;std::size_t count=0;std::size_t fail=SIZE_MAX; }
void* operator new(std::size_t n) {
    if(allocation::armed) {++allocation::count;if(allocation::fail!=SIZE_MAX) {if(allocation::fail==0) throw std::bad_alloc();--allocation::fail;}}
    if(void* p=std::malloc(n?n:1)) return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
namespace aioi {double frozen_evaluate(const EdgeLikelihood&,double);std::array<double,3> frozen_derivatives(const EdgeLikelihood&,double);}
namespace {
std::size_t checks=0;
void expect(bool x,const char* why) {++checks;if(!x) throw std::runtime_error(why);}
void bits(double a,double b) {expect(std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b),"floating bits differ");}
std::string tree_shape(unsigned a,unsigned b) {if(b-a==1) return "g"+std::to_string(a)+":0.07";auto m=(a+b)/2;return "("+tree_shape(a,m)+","+tree_shape(m,b)+"):0.1";}
aioi::EdgeLikelihood actual(std::string model,unsigned sites,bool incremental=true) {
    const bool aa=model.starts_with("LG")||model.starts_with("WAG");const auto dt=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::Alignment a;a.datatype=dt;a.sites=a.columns=sites;std::mt19937_64 rng(2026102301);
    const auto n=aa?20U:4U;const auto all=(std::uint64_t{1}<<n)-1;
    for(unsigned taxon=0;taxon<16;++taxon) {auto& masks=a.masks["g"+std::to_string(taxon)];for(unsigned site=0;site<sites;++site) {
        auto mask=std::uint64_t{1}<<(rng()%n);if(site%11==0) mask=all;else if(site%7==0) mask|=std::uint64_t{1}<<(rng()%n);masks.push_back(mask);
    }}
    aioi::SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=.3;p.frequencies={.17,.23,.29,.31};
    auto t=aioi::parse_newick(tree_shape(0,16)+";",false);t.nodes[aioi::postorder(t).front()].length=0;
    aioi::SequenceLikelihood backend(a,aioi::make_substitution(aioi::parse_model(model,dt),dt,p),incremental);
    return backend.edge_likelihood(t,*t.nodes[t.root].children.begin());
}
aioi::EdgeLikelihood synthetic(std::size_t n,std::size_t cats,unsigned sites=32) {
    aioi::EdgeLikelihood e;auto& s=e.substitution;s.states=n;s.frequencies.assign(n,1./n);s.rates.resize(cats);s.weights.resize(cats);s.eigenvalues.resize(n);s.eigenvectors.assign(n*n,0);s.q.assign(n*n,0);
    for(std::size_t k=0;k<n;++k) {s.eigenvectors[k*n+k]=1;s.eigenvalues[k]=-.01*(k+1);s.q[k*n+k]=s.eigenvalues[k];}
    for(std::size_t c=0;c<cats;++c) {s.rates[c]=.2+.05*c;s.weights[c]=1./cats;}
    e.pattern_weights.resize(sites);e.log_scales.resize(sites*cats);e.inside.resize(sites*cats*n);e.outside.resize(sites*cats*n);e.coefficients.resize(sites*cats*n);
    for(unsigned site=0;site<sites;++site) {e.pattern_weights[site]=1+site%3;for(std::size_t c=0;c<cats;++c) {e.log_scales[site*cats+c]=-.03*site;for(std::size_t k=0;k<n;++k) {auto i=(site*cats+c)*n+k;e.inside[i]=.2+.01*((site+k)%17);e.outside[i]=.3+.01*((c+k)%13);e.coefficients[i]=e.inside[i]*e.outside[i];}}}
    e.prepare_mixture();return e;
}
void compare(const aioi::EdgeLikelihood& e,double l) {bits(e.evaluate(l),aioi::frozen_evaluate(e,l));const auto a=e.derivatives(l),b=aioi::frozen_derivatives(e,l);for(unsigned k=0;k<3;++k) bits(a[k],b[k]);}
void verify() {
    const double lengths[]={-0.,0.,std::numeric_limits<double>::denorm_min(),1e-12,.01,.5,10.};
    for(const std::string name:{"JC","JC+I","GTR+G4+I","HKY+G8+I","LG+G4+I","WAG+G8+I","LG+G16+I"}) for(bool incremental:{false,true}) {
        auto e=actual(name,128,incremental);for(bool cached:{true,false}) {if(!cached) {e.mixture_centers.clear();e.category_scales.clear();}for(double l:lengths) compare(e,l);}
        for(double bad:{-1.,double(INFINITY),double(NAN)}) for(bool derivative:{false,true}) {
            int codes[2]={};std::string messages[2];for(unsigned mode=0;mode<2;++mode) try {if(derivative) {if(mode) e.derivatives(bad);else aioi::frozen_derivatives(e,bad);}else {if(mode)e.evaluate(bad);else aioi::frozen_evaluate(e,bad);}}catch(const aioi::Error& err) {codes[mode]=static_cast<int>(err.code());messages[mode]=err.what();}
            expect(codes[0]!=0&&codes[0]==codes[1]&&messages[0]==messages[1],"invalid length contract changed");
        }
    }
    for(auto [n,c]:{std::pair{4U,0U},{4U,8U},{4U,9U},{20U,8U},{20U,9U},{21U,8U},{24U,9U},{24U,33U}}) {
        auto e=synthetic(n,c);for(double l:lengths) compare(e,l);
        if(c) {
            e.substitution.weights[0]=0;e.substitution.rates[c-1]=0;e.substitution.eigenvalues[n-1]*=1.25;e.coefficients.back()*=1.1;e.prepare_mixture();for(double l:lengths) compare(e,l);
            std::fill(e.log_scales.begin(),e.log_scales.end(),-1000);e.log_scales.front()=-INFINITY;e.prepare_mixture();for(double l:lengths) compare(e,l);
            e.mixture_centers.clear();e.category_scales.clear();for(double l:lengths) compare(e,l);
            std::fill(e.inside.begin(),e.inside.end(),0);std::fill(e.coefficients.begin(),e.coefficients.end(),0);for(double l:lengths) compare(e,l);
        }
    }
    // Independent snapshots survive public resize/reassignment; no persistent scratch.
    auto mutable_e=actual("GTR+G4+I",32);const auto saved=mutable_e;compare(mutable_e,.1);mutable_e=synthetic(24,9);compare(mutable_e,.1);mutable_e=saved;compare(mutable_e,.1);
    // Every original and candidate allocation-failure position unwinds cleanly.
    for(auto e:{actual("LG+G4+I",16),synthetic(24,9,4)}) for(bool derivative:{false,true}) for(bool frozen:{false,true}) {
        allocation::armed=true;allocation::count=0;allocation::fail=SIZE_MAX;
        if(derivative) {if(frozen) aioi::frozen_derivatives(e,0);else e.derivatives(0);}else {if(frozen) aioi::frozen_evaluate(e,0);else e.evaluate(0);}allocation::armed=false;const auto count=allocation::count;
        for(std::size_t i=0;i<count;++i) {bool failed=false;allocation::fail=i;allocation::armed=true;try {if(derivative) {if(frozen) aioi::frozen_derivatives(e,0);else e.derivatives(0);}else {if(frozen) aioi::frozen_evaluate(e,0);else e.evaluate(0);}}catch(const std::bad_alloc&) {failed=true;}allocation::armed=false;allocation::fail=SIZE_MAX;expect(failed,"allocation injection did not fail");compare(e,0);}
    }
    std::cout<<"{\"status\":\"success\",\"bit_checks_and_contract_checks\":"<<checks<<"}\n";
}
}
int main(int argc,char** argv) {try {
    if(argc==2&&std::string(argv[1])=="verify") {verify();return 0;}
    if(argc!=7) throw std::runtime_error("usage: driver baseline|candidate model sites normal|zero evaluate|derivatives work_multiplier");
    const bool frozen=std::string(argv[1])=="frozen",zero=std::string(argv[4])=="zero",derivative=std::string(argv[5])=="derivatives";const std::string model=argv[2];
    auto e=model=="public24x9"?synthetic(24,9,static_cast<unsigned>(std::stoul(argv[3]))):actual(model,static_cast<unsigned>(std::stoul(argv[3])));
    const auto n=e.substitution.states,c=e.substitution.rates.size(),p=e.pattern_weights.size();
    const auto iterations=std::max<std::size_t>(3,static_cast<std::size_t>(20000000*std::stoull(argv[6]))/(p*n*c+(zero?c*n*n*n:0)));
    const auto length=zero?0.:.13;std::uint64_t checksum=0;
    auto run=[&] {for(std::size_t i=0;i<iterations;++i) {if(derivative) {const auto a=frozen?aioi::frozen_derivatives(e,length):e.derivatives(length);for(double v:a) checksum=(checksum*1099511628211ULL)^std::bit_cast<std::uint64_t>(v);}else {const auto v=frozen?aioi::frozen_evaluate(e,length):e.evaluate(length);checksum=(checksum*1099511628211ULL)^std::bit_cast<std::uint64_t>(v);}}};
    run();allocation::count=0;allocation::armed=true;allocation::fail=SIZE_MAX;
    if(derivative) {if(frozen) aioi::frozen_derivatives(e,length);else e.derivatives(length);}else {if(frozen) aioi::frozen_evaluate(e,length);else e.evaluate(length);}
    allocation::armed=false;const auto allocations_per_call=allocation::count;const auto start=std::chrono::steady_clock::now();run();const auto end=std::chrono::steady_clock::now();
    rusage r{};getrusage(RUSAGE_SELF,&r);std::cout<<"{\"status\":\"success\",\"seconds\":"<<std::chrono::duration<double>(end-start).count()<<",\"iterations\":"<<iterations<<",\"allocations\":"<<allocations_per_call<<",\"allocation_probe_calls\":1,\"allocations_per_call\":"<<allocations_per_call<<",\"patterns\":"<<p<<",\"states\":"<<n<<",\"categories\":"<<c<<",\"checksum\":\""<<checksum<<"\",\"peak_rss_bytes\":"<<r.ru_maxrss<<",\"cpu_seconds\":"<<(r.ru_utime.tv_sec+r.ru_utime.tv_usec*1e-6+r.ru_stime.tv_sec+r.ru_stime.tv_usec*1e-6)<<"}\n";
    return 0;
}catch(const std::exception& e) {allocation::armed=false;std::cerr<<e.what()<<'\n';return 1;}}
