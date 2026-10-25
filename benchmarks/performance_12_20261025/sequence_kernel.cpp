#include "aioi/likelihood.hpp"
#include "aioi/sha256.hpp"
#include <array>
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
#include <stdexcept>
#include <string>
#include <string_view>
#include <sys/resource.h>

namespace allocations {
bool enabled=false;
std::uint64_t calls=0,bytes=0;
#ifdef AIOI_DISABLE_ALLOCATION_COUNT
constexpr bool supported=false;
#else
constexpr bool supported=true;
void record(std::size_t size) noexcept {if(enabled) {++calls;bytes+=size;}}
#endif
struct Probe {Probe() {calls=bytes=0;enabled=true;} ~Probe() {enabled=false;}};
}
#ifndef AIOI_DISABLE_ALLOCATION_COUNT
// Single-thread C++ new requests only: direct C malloc calls are not counted.
void* operator new(std::size_t size) {
    allocations::record(size);
    if(void* p=std::malloc(size?size:1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {return ::operator new(size);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
void* operator new(std::size_t size,std::align_val_t alignment) {
    allocations::record(size);void* p=nullptr;
    const auto a=static_cast<std::size_t>(alignment);
    if(posix_memalign(&p,a<sizeof(void*)?sizeof(void*):a,size?size:1)==0) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n,std::align_val_t a) {return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t) noexcept {std::free(p);}
void operator delete[](void* p,std::align_val_t) noexcept {std::free(p);}
void operator delete(void* p,std::size_t,std::align_val_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t,std::align_val_t) noexcept {std::free(p);}
void* operator new(std::size_t n,const std::nothrow_t&) noexcept {try{return ::operator new(n);}catch(...){return nullptr;}}
void* operator new[](std::size_t n,const std::nothrow_t&) noexcept {return ::operator new(n,std::nothrow);}
void operator delete(void* p,const std::nothrow_t&) noexcept {std::free(p);}
void operator delete[](void* p,const std::nothrow_t&) noexcept {std::free(p);}
void* operator new(std::size_t n,std::align_val_t a,const std::nothrow_t&) noexcept {try{return ::operator new(n,a);}catch(...){return nullptr;}}
void* operator new[](std::size_t n,std::align_val_t a,const std::nothrow_t&) noexcept {return ::operator new(n,a,std::nothrow);}
void operator delete(void* p,std::align_val_t,const std::nothrow_t&) noexcept {std::free(p);}
void operator delete[](void* p,std::align_val_t,const std::nothrow_t&) noexcept {std::free(p);}
#endif

namespace {
constexpr std::uint64_t seed=2026102502;
constexpr std::array<double,32> lengths{0.,-0.,1e-12,1e-10,1e-8,1e-6,1e-4,.001,.003,.005,.01,.025,.05,.075,.1,.15,.2,.3,.4,.5,.7,1.,1.5,2.,3.,5.,7.,10.,20.,30.,50.,100.};
void integer(std::string& data,std::uint64_t n) {for(unsigned b=0;b<8;++b) data.push_back(static_cast<char>((n>>(b*8))&255));}
void number(std::string& data,double n) {integer(data,std::bit_cast<std::uint64_t>(n));}
void text(std::string& data,std::string_view s) {integer(data,s.size());data.append(s);}
void vector(std::string& data,const std::vector<double>& values) {integer(data,values.size());for(double x:values) number(data,x);}
void model_bits(std::string& data,const aioi::Substitution& s) {
    integer(data,s.states);vector(data,s.frequencies);vector(data,s.q);vector(data,s.rates);vector(data,s.weights);
    vector(data,s.eigenvalues);vector(data,s.eigenvectors);vector(data,s.empirical_exchangeabilities);
}
std::uint64_t peak_rss() {
    rusage usage{};if(getrusage(RUSAGE_SELF,&usage)!=0) throw std::runtime_error("getrusage failed");
#ifdef __APPLE__
    return static_cast<std::uint64_t>(usage.ru_maxrss);
#else
    return static_cast<std::uint64_t>(usage.ru_maxrss)*1024;
#endif
}
double cpu_seconds() {
    rusage u{};if(getrusage(RUSAGE_SELF,&u)!=0) throw std::runtime_error("getrusage failed");
    return static_cast<double>(u.ru_utime.tv_sec+u.ru_stime.tv_sec)+static_cast<double>(u.ru_utime.tv_usec+u.ru_stime.tv_usec)*1e-6;
}
struct Timing {double wall=0,cpu=0;std::uint64_t rss=0;};
template<class F> Timing timed(F&& operation) {
    if(allocations::enabled) throw std::runtime_error("allocation counter active during timing");
    const double cpu=cpu_seconds();const auto start=std::chrono::steady_clock::now();operation();
    const auto end=std::chrono::steady_clock::now();const double consumed=cpu_seconds()-cpu;
    return {std::chrono::duration<double>(end-start).count(),consumed,peak_rss()};
}
aioi::Tree balanced(std::size_t tips) {
    aioi::Tree tree;tree.nodes.reserve(2*tips-1);
    auto add=[&](auto&& self,std::size_t first,std::size_t last)->aioi::NodeId {
        const auto id=tree.nodes.size();tree.nodes.emplace_back();tree.nodes[id].length=.13;
        if(last-first==1) {tree.nodes[id].label="t"+std::to_string(first);tree.nodes[id].length=.17;}
        else {
            const auto mid=first+(last-first)/2;const auto a=self(self,first,mid),b=self(self,mid,last);
            tree.nodes[id].children={a,b};tree.nodes[a].parent=id;tree.nodes[b].parent=id;
        }
        return id;
    };
    tree.root=add(add,0,tips);tree.nodes[tree.root].length.reset();return tree;
}
aioi::Alignment alignment(std::size_t tips,std::size_t sites,aioi::Datatype datatype,std::size_t states) {
    aioi::Alignment a;a.datatype=datatype;a.sites=a.columns=sites;std::mt19937_64 random(seed);
    for(std::size_t tip=0;tip<tips;++tip) {
        auto& row=a.masks["t"+std::to_string(tip)];row.reserve(sites);
        for(std::size_t site=0;site<sites;++site) {
            const auto r=random();std::uint64_t mask=std::uint64_t{1}<<(r%states);
            if(site==0) mask=1;
            else if(site==1||r%37==0) mask=(std::uint64_t{1}<<states)-1;
            row.push_back(mask);
        }
    }
    return a;
}
std::size_t positive_integer(const char* argument) {
    std::size_t used=0;const auto value=std::stoull(argument,&used);
    if(argument[0]=='-'||argument[used]!='\0'||value==0||value>std::numeric_limits<std::size_t>::max()) throw std::runtime_error("sites and loops must be positive integers");
    return static_cast<std::size_t>(value);
}
void profile_bits(std::string& data,const aioi::EdgeLikelihood& p) {
    model_bits(data,p.substitution);vector(data,p.pattern_weights);vector(data,p.coefficients);vector(data,p.log_scales);
    vector(data,p.inside);vector(data,p.outside);vector(data,p.mixture_centers);vector(data,p.category_scales);
    for(double length:lengths) {number(data,length);number(data,p.evaluate(length));for(double d:p.derivatives(length)) number(data,d);}
}
}

int main(int argc,char** argv) {try {
    if(argc!=5) throw std::runtime_error("usage: sequence_kernel shared|profile|transition JC|GTR+G4+I|LG+G4+I SITES LOOPS");
    const std::string mode=argv[1],name=argv[2];const auto sites=positive_integer(argv[3]),loops=positive_integer(argv[4]);
    if(mode!="shared"&&mode!="profile"&&mode!="transition") throw std::runtime_error("unknown mode");
    if(name!="JC"&&name!="GTR+G4+I"&&name!="LG+G4+I") throw std::runtime_error("unknown model");
    if(mode=="transition"&&loops>std::numeric_limits<std::size_t>::max()/lengths.size()) throw std::runtime_error("operation count overflow");
    const auto datatype=name=="LG+G4+I"?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
    parameters.frequencies={.17,.23,.29,.31};parameters.exchangeabilities={.4,1.2,.6,1.7,.8,1.};
    const auto substitution=aioi::make_substitution(aioi::parse_model(name,datatype),datatype,parameters);
    std::string input_bytes;model_bits(input_bytes,substitution);integer(input_bytes,seed);integer(input_bytes,sites);text(input_bytes,mode);
    std::string output_bytes,backend="none";Timing timing;std::size_t taxa=0,patterns=0,per_loop=1;
    std::uint64_t allocated_calls=0,allocated_bytes=0;
    if(mode=="transition") {
        std::array<std::vector<double>,lengths.size()> matrices;
        for(std::size_t i=0;i<lengths.size();++i) {number(input_bytes,lengths[i]);matrices[i]=substitution.transition(lengths[i]);}
        {allocations::Probe probe;for(std::size_t i=0;i<lengths.size();++i) matrices[i]=substitution.transition(lengths[i]);}
        allocated_calls=allocations::calls;allocated_bytes=allocations::bytes;
        timing=timed([&]{for(std::size_t loop=0;loop<loops;++loop) for(std::size_t i=0;i<lengths.size();++i) matrices[i]=substitution.transition(lengths[i]);});
        for(const auto& matrix:matrices) vector(output_bytes,matrix);per_loop=lengths.size();
    } else {
        taxa=mode=="shared"?1000:16;auto tree=balanced(taxa);const auto a=alignment(taxa,sites,datatype,substitution.states);
        text(input_bytes,aioi::canonical_newick(tree));
        for(const auto& [label,row]:a.masks) {text(input_bytes,label);integer(input_bytes,row.size());for(auto mask:row) integer(input_bytes,mask);}
        aioi::SequenceLikelihood likelihood(a,substitution,true,mode=="shared");backend=likelihood.backend();patterns=likelihood.pattern_count();
        if(mode=="shared"&&backend!="aioi-native-double-shared") throw std::runtime_error("shared-root backend was not selected");
        const double initial=likelihood.evaluate(tree);if(!std::isfinite(initial)) throw std::runtime_error("nonfinite initial score");number(output_bytes,initial);
        if(mode=="shared") {
            double probe_score=0;{allocations::Probe probe;probe_score=likelihood.evaluate(tree);}
            allocated_calls=allocations::calls;allocated_bytes=allocations::bytes;number(output_bytes,probe_score);
            std::vector<double> scores(loops);
            timing=timed([&]{for(std::size_t loop=0;loop<loops;++loop) scores[loop]=likelihood.evaluate(tree);});vector(output_bytes,scores);
        } else {
            const auto edge=tree.nodes[tree.root].children.front();aioi::EdgeLikelihood profile;likelihood.prepare_edge_likelihood(tree,edge,profile);
            {allocations::Probe probe;likelihood.prepare_edge_likelihood(tree,edge,profile);}
            allocated_calls=allocations::calls;allocated_bytes=allocations::bytes;
            timing=timed([&]{for(std::size_t loop=0;loop<loops;++loop) likelihood.prepare_edge_likelihood(tree,edge,profile);});profile_bits(output_bytes,profile);
        }
    }
    const auto input_sha=aioi::sha256(input_bytes),fingerprint=aioi::sha256(output_bytes);
    std::cout<<std::setprecision(17)<<"{\"mode\":"<<aioi::json_string(mode)<<",\"model\":"<<aioi::json_string(name)
      <<",\"sites\":"<<sites<<",\"patterns\":"<<patterns<<",\"taxa\":"<<taxa<<",\"states\":"<<substitution.states<<",\"categories\":"<<substitution.rates.size()
      <<",\"loops\":"<<loops<<",\"operations_per_loop\":"<<per_loop<<",\"operation_count\":"<<loops*per_loop<<",\"seed\":"<<seed<<",\"backend\":"<<aioi::json_string(backend)
      <<",\"input_sha256\":\""<<input_sha<<"\",\"correctness_fingerprint\":\""<<fingerprint<<"\",\"fingerprint_bytes\":"<<output_bytes.size()
      <<",\"allocation_probe_operations\":"<<per_loop<<",\"allocation_count_supported\":"<<(allocations::supported?"true":"false")<<",\"allocation_count\":"<<allocated_calls<<",\"allocation_bytes\":"<<allocated_bytes
      <<",\"inner_seconds\":"<<timing.wall<<",\"cpu_seconds\":"<<timing.cpu<<",\"peak_rss_bytes\":"<<timing.rss<<"}\n";
    return 0;
} catch(const std::exception& e) {allocations::enabled=false;std::cerr<<e.what()<<'\n';return 1;}}
